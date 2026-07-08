"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, useState } from "react";

import {
  completeSession,
  createSession,
  fetchSession,
  uploadSessionSegment,
} from "@/lib/session-api";
import {
  canUseMicrophoneRecording,
  formatRecordingSeconds,
  getMicrophoneBlockedHelp,
  getSupportedRecordingMime,
  recordingMimeToExtension,
} from "@/lib/recording";
import {
  createRecordingKeepAlive,
  isRecorderActive,
  RECORDING_CHUNK_MS,
} from "@/lib/recording-keepalive";
import {
  formatSliceDurationLabel,
  SEGMENT_SLICE_MINUTES,
  segmentEndReasonLabel,
  SESSION_TYPE_LABELS,
  type MeetingSession,
  type MeetingSessionType,
  type SegmentEndReason,
} from "@/lib/sessions";

type Phase = "setup" | "recording" | "completed";

function SessionRecordFallback() {
  return (
    <main className="min-h-screen bg-slate-100 px-4 py-8 text-slate-900">
      <div className="mx-auto max-w-2xl">
        <p className="text-sm text-slate-500">세션 녹음 화면을 불러오는 중...</p>
      </div>
    </main>
  );
}

function SessionRecordContent() {
  const searchParams = useSearchParams();
  const resumeSessionId = searchParams.get("sessionId");

  const [phase, setPhase] = useState<Phase>("setup");
  const [title, setTitle] = useState("");
  const [sessionType, setSessionType] = useState<MeetingSessionType>("general_meeting");
  const [session, setSession] = useState<MeetingSession | null>(null);

  const [isRecording, setIsRecording] = useState(false);
  const [segmentSeconds, setSegmentSeconds] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [statusMessage, setStatusMessage] = useState("");
  const [backgroundHint, setBackgroundHint] = useState(false);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const recordedChunksRef = useRef<Blob[]>([]);
  const streamRef = useRef<MediaStream | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const segmentSecondsRef = useRef(0);
  const segmentStartedAtRef = useRef<string | null>(null);
  const segmentWallClockStartRef = useRef<number>(0);
  const mimeTypeRef = useRef("");
  const autoSplitLockRef = useRef(false);
  const isRecordingRef = useRef(false);
  const intentionalStopRef = useRef(false);
  const recoveringRef = useRef(false);
  const keepAliveRef = useRef(createRecordingKeepAlive());
  const recoverRecordingRef = useRef<() => void>(() => {});

  const recordingAllowed = canUseMicrophoneRecording();

  const stopRecordingTimer = () => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  };

  const syncSegmentSecondsFromWallClock = useCallback(() => {
    if (!segmentWallClockStartRef.current) {
      return;
    }
    const elapsed = Math.floor((Date.now() - segmentWallClockStartRef.current) / 1000);
    segmentSecondsRef.current = elapsed;
    setSegmentSeconds(elapsed);
  }, []);

  const refreshSession = useCallback(async (sessionId: string) => {
    const data = await fetchSession(sessionId);
    setSession(data);
    return data;
  }, []);

  useEffect(() => {
    isRecordingRef.current = isRecording;
  }, [isRecording]);

  useEffect(() => {
    return () => {
      stopRecordingTimer();
      intentionalStopRef.current = true;
      void keepAliveRef.current.deactivate();
      streamRef.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  useEffect(() => {
    if (!resumeSessionId) return;

    void (async () => {
      try {
        const data = await fetchSession(resumeSessionId);
        if (data.status === "completed") {
          setSession(data);
          setPhase("completed");
          return;
        }
        setSession(data);
        setTitle(data.title);
        setSessionType(data.session_type);
        setPhase("recording");
        setStatusMessage("기존 세션을 이어서 녹음할 수 있습니다.");
      } catch (err) {
        setError(err instanceof Error ? err.message : "세션 불러오기 실패");
      }
    })();
  }, [resumeSessionId]);

  const bindStreamRecovery = useCallback(
    (stream: MediaStream, recover: () => void) => {
      stream.getAudioTracks().forEach((track) => {
        track.onended = () => {
          if (intentionalStopRef.current || !isRecordingRef.current) {
            return;
          }
          recover();
        };
      });
    },
    [],
  );

  const recoverRecording = useCallback(async () => {
    if (
      recoveringRef.current ||
      intentionalStopRef.current ||
      !isRecordingRef.current ||
      uploading
    ) {
      return;
    }

    recoveringRef.current = true;
    setStatusMessage("다른 앱 사용 감지 — 녹음 연결을 복구하는 중…");

    try {
      mediaRecorderRef.current = null;
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;

      const mimeType = mimeTypeRef.current || getSupportedRecordingMime();
      if (!mimeType) {
        throw new Error("녹음 형식을 지원하지 않습니다.");
      }

      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      const recorder = new MediaRecorder(stream, { mimeType });
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          recordedChunksRef.current.push(event.data);
        }
      };
      recorder.onerror = () => {
        if (!intentionalStopRef.current && isRecordingRef.current) {
          recoverRecordingRef.current();
        }
      };

      bindStreamRecovery(stream, () => {
        recoverRecordingRef.current();
      });

      recorder.start(RECORDING_CHUNK_MS);
      mediaRecorderRef.current = recorder;

      await keepAliveRef.current.onPageVisible(stream);
      syncSegmentSecondsFromWallClock();
      setStatusMessage("녹음이 이어지고 있습니다. 종료는 아래 버튼으로만 가능합니다.");
      setBackgroundHint(false);
    } catch (err) {
      setIsRecording(false);
      isRecordingRef.current = false;
      stopRecordingTimer();
      setError(
        err instanceof Error
          ? err.message
          : "녹음 복구에 실패했습니다. 녹음 시작을 다시 눌러주세요.",
      );
    } finally {
      recoveringRef.current = false;
    }
  }, [bindStreamRecovery, syncSegmentSecondsFromWallClock, uploading]);

  recoverRecordingRef.current = () => {
    void recoverRecording();
  };

  const ensureRecorderActive = useCallback(async () => {
    if (
      intentionalStopRef.current ||
      !isRecordingRef.current ||
      recoveringRef.current ||
      uploading
    ) {
      return;
    }

    if (isRecorderActive(mediaRecorderRef.current, streamRef.current)) {
      syncSegmentSecondsFromWallClock();
      return;
    }

    await recoverRecording();
  }, [recoverRecording, syncSegmentSecondsFromWallClock, uploading]);

  useEffect(() => {
    const onVisibilityChange = () => {
      if (document.visibilityState === "hidden") {
        if (isRecordingRef.current) {
          setBackgroundHint(true);
        }
        return;
      }

      if (!isRecordingRef.current) {
        return;
      }

      syncSegmentSecondsFromWallClock();
      void keepAliveRef.current.onPageVisible(streamRef.current);
      void ensureRecorderActive();
    };

    const onPageShow = () => {
      if (!isRecordingRef.current) {
        return;
      }
      syncSegmentSecondsFromWallClock();
      void ensureRecorderActive();
    };

    document.addEventListener("visibilitychange", onVisibilityChange);
    window.addEventListener("pageshow", onPageShow);

    return () => {
      document.removeEventListener("visibilitychange", onVisibilityChange);
      window.removeEventListener("pageshow", onPageShow);
    };
  }, [ensureRecorderActive, syncSegmentSecondsFromWallClock]);

  const startRecordingInternal = useCallback(async () => {
    setError("");
    intentionalStopRef.current = false;

    if (!canUseMicrophoneRecording()) {
      setError(getMicrophoneBlockedHelp());
      return;
    }

    const mimeType = getSupportedRecordingMime();
    if (!mimeType) {
      setError("이 브라우저는 녹음 형식을 지원하지 않습니다.");
      return;
    }

    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    streamRef.current = stream;
    mimeTypeRef.current = mimeType;

    const recorder = new MediaRecorder(stream, { mimeType });
    recordedChunksRef.current = [];

    recorder.ondataavailable = (event) => {
      if (event.data.size > 0) {
        recordedChunksRef.current.push(event.data);
      }
    };
    recorder.onerror = () => {
      if (!intentionalStopRef.current && isRecordingRef.current) {
        recoverRecordingRef.current();
      }
    };

    bindStreamRecovery(stream, () => {
      recoverRecordingRef.current();
    });

    recorder.start(RECORDING_CHUNK_MS);
    mediaRecorderRef.current = recorder;

    await keepAliveRef.current.activate(stream);

    segmentStartedAtRef.current = new Date().toISOString();
    segmentWallClockStartRef.current = Date.now();
    segmentSecondsRef.current = 0;
    setSegmentSeconds(0);
    setIsRecording(true);
    isRecordingRef.current = true;
    setBackgroundHint(false);

    stopRecordingTimer();
    timerRef.current = setInterval(syncSegmentSecondsFromWallClock, 500);
  }, [bindStreamRecovery, recoverRecording, syncSegmentSecondsFromWallClock]);

  const stopRecorderAndGetFile = (): Promise<File> => {
    return new Promise((resolve, reject) => {
      const recorder = mediaRecorderRef.current;
      if (!recorder || recorder.state === "inactive") {
        reject(new Error("녹음 중이 아닙니다."));
        return;
      }

      intentionalStopRef.current = true;

      recorder.onstop = () => {
        const type = recorder.mimeType || mimeTypeRef.current || "audio/webm";
        const blob = new Blob(recordedChunksRef.current, { type });
        const extension = recordingMimeToExtension(type);
        const seq = (session?.segments?.length ?? 0) + 1;
        const filename = `session_${session?.session_id ?? "unknown"}_seg${seq}.${extension}`;
        const file = new File([blob], filename, { type });
        resolve(file);
      };

      recorder.stop();
      stopRecordingTimer();
      setIsRecording(false);
      isRecordingRef.current = false;
      setBackgroundHint(false);
      void keepAliveRef.current.deactivate();
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
      mediaRecorderRef.current = null;
    });
  };

  const handleStartSession = async () => {
    setError("");
    try {
      const created = await createSession(title, sessionType);
      setSession(created);
      setPhase("recording");
      setStatusMessage("녹음 시작을 눌러주세요.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "세션 시작 실패");
    }
  };

  const handleEndSegment = useCallback(
    async (endReason: SegmentEndReason, continueRecording: boolean) => {
      if (!session || uploading) {
        return;
      }

      if (!isRecordingRef.current) {
        if (endReason === "session_end") {
          return;
        }
        setError("녹음 중일 때만 구간을 종료할 수 있습니다.");
        return;
      }

      setUploading(true);
      setError("");

      try {
        const durationSec = segmentSecondsRef.current;
        const file = await stopRecorderAndGetFile();

        if (!file) {
          throw new Error("업로드할 녹음 파일이 없습니다.");
        }

        const result = await uploadSessionSegment(session.session_id, file, {
          recordingDurationSec: durationSec,
          endReason,
          segmentStartedAt: segmentStartedAtRef.current ?? undefined,
        });

        const updated = await refreshSession(session.session_id);
        setStatusMessage(
          `구간 ${result.seq} 업로드 완료 (${segmentEndReasonLabel(endReason, session?.segment_slice_minutes)})`,
        );

        if (continueRecording && updated.status === "recording") {
          segmentStartedAtRef.current = null;
          segmentWallClockStartRef.current = 0;
          segmentSecondsRef.current = 0;
          setSegmentSeconds(0);
          await startRecordingInternal();
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "구간 업로드 실패");
      } finally {
        setUploading(false);
        autoSplitLockRef.current = false;
      }
    },
    [session, uploading, refreshSession, startRecordingInternal],
  );

  const sliceMinutes = session?.segment_slice_minutes ?? SEGMENT_SLICE_MINUTES;
  const sliceSeconds = sliceMinutes * 60;

  useEffect(() => {
    if (
      !isRecording ||
      uploading ||
      segmentSeconds < sliceSeconds ||
      autoSplitLockRef.current
    ) {
      return;
    }

    autoSplitLockRef.current = true;
    void handleEndSegment("auto_30min", true);
  }, [segmentSeconds, isRecording, uploading, handleEndSegment, sliceSeconds]);

  const handleStartRecording = async () => {
    try {
      await startRecordingInternal();
      setStatusMessage("녹음 중입니다. 종료는 아래 버튼으로만 가능합니다.");
    } catch (err) {
      const name = err instanceof DOMException ? err.name : "";
      if (name === "NotAllowedError" || name === "PermissionDeniedError") {
        setError("마이크 권한이 거부되었습니다.");
      } else {
        setError(err instanceof Error ? err.message : "녹음 시작 실패");
      }
    }
  };

  const handleEndSession = async () => {
    if (!session || uploading) return;

    setError("");

    try {
      if (isRecording) {
        await handleEndSegment("session_end", false);
      } else {
        setUploading(true);
      }

      await completeSession(session.session_id);
      await refreshSession(session.session_id);
      setPhase("completed");
      setStatusMessage("세션이 종료되었습니다.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "세션 종료 실패");
    } finally {
      setUploading(false);
    }
  };

  const sliceRemaining = Math.max(0, sliceSeconds - segmentSeconds);
  const sliceProgress = Math.min(100, (segmentSeconds / sliceSeconds) * 100);

  return (
    <main className="min-h-screen bg-slate-100 px-4 py-8 text-slate-900 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-3xl space-y-6">
        <header className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h1 className="text-2xl font-bold">세션 녹음</h1>
              <p className="mt-2 text-sm text-slate-600">
                {formatSliceDurationLabel(sliceMinutes)} 구간마다 자동 또는 수동으로 업로드합니다.
                다른 앱을 사용해도 녹음은 계속되며, 종료는 아래 버튼으로만 가능합니다.
              </p>
            </div>
            <Link
              href="/sessions"
              className="text-sm font-medium text-blue-600 hover:text-blue-800"
            >
              ← 세션 목록
            </Link>
          </div>
        </header>

        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}

        {backgroundHint && isRecording && (
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
            백그라운드에서도 녹음을 유지합니다. 이 화면으로 돌아오면 자동으로 연결을 복구합니다.
          </div>
        )}

        {statusMessage && !error && (
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
            {statusMessage}
          </div>
        )}

        {phase === "setup" && (
          <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <label className="block text-sm font-medium text-slate-700">
              제목
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="예: O월 O일 법률 상담"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </label>
            <label className="block text-sm font-medium text-slate-700">
              유형
              <select
                value={sessionType}
                onChange={(e) => setSessionType(e.target.value as MeetingSessionType)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {Object.entries(SESSION_TYPE_LABELS).map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            <button
              type="button"
              onClick={() => void handleStartSession()}
              className="w-full rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"
            >
              세션 시작
            </button>
          </section>
        )}

        {phase === "recording" && session && (
          <section className="space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <div>
              <p className="text-lg font-semibold">{session.title}</p>
            </div>

            <div className="rounded-xl bg-slate-50 p-4">
              <div className="flex flex-wrap items-end justify-between gap-2">
                <div>
                  <p className="text-xs text-slate-500">현재 구간</p>
                  <p className="text-3xl font-mono font-bold tabular-nums">
                    {formatRecordingSeconds(segmentSeconds)}
                  </p>
                  {isRecording && (
                    <p className="mt-1 text-xs font-medium text-red-600">● 녹음 중</p>
                  )}
                </div>
                <div className="text-right text-xs text-slate-500">
                  <p>{formatSliceDurationLabel(sliceMinutes)} 자동 분할까지</p>
                  <p className="font-mono text-sm text-slate-700">
                    {formatRecordingSeconds(sliceRemaining)}
                  </p>
                </div>
              </div>
              <div className="mt-3 h-2 overflow-hidden rounded-full bg-slate-200">
                <div
                  className="h-full bg-blue-500 transition-all"
                  style={{ width: `${sliceProgress}%` }}
                />
              </div>
            </div>

            <div className="flex flex-col gap-2 items-center">
              {!isRecording && !uploading && (
                <button
                  type="button"
                  onClick={() => void handleStartRecording()}
                  className="rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white hover:bg-red-700 w-1/2"
                >
                  ● 녹음 시작
                </button>
              )}
              {isRecording && (
                <button
                  type="button"
                  disabled={uploading}
                  onClick={() => void handleEndSegment("manual", true)}
                  className="rounded-lg bg-amber-600 px-4 py-2 text-sm font-semibold text-white hover:bg-amber-700 disabled:opacity-50"
                >
                  구간 종료 및 업로드 (다음 구간 계속)
                </button>
              )}
              <button
                type="button"
                disabled={uploading}
                onClick={() => void handleEndSession()}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50 w-1/2"
              >
                세션 종료
              </button>
            </div>

            {!recordingAllowed && (
              <p className="text-xs text-amber-700">{getMicrophoneBlockedHelp()}</p>
            )}

            {uploading && (
              <p className="text-sm text-slate-500">구간 업로드 중… 잠시만 기다려주세요.</p>
            )}

            {session.segments && session.segments.length > 0 && (
              <div>
                <h2 className="text-sm font-semibold text-slate-800">업로드된 구간</h2>
                <ul className="mt-2 space-y-2">
                  {[...session.segments]
                    .sort((a, b) => a.seq - b.seq)
                    .map((segment) => (
                      <li
                        key={segment.segment_id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 px-3 py-2 text-sm"
                      >
                        <span>
                          #{segment.seq} · {segmentEndReasonLabel(segment.end_reason, sliceMinutes)} ·{" "}
                          {segment.recording_duration_sec != null
                            ? formatRecordingSeconds(segment.recording_duration_sec)
                            : "-"}
                        </span>
                        <Link
                          href={`/jobs/${segment.job_id}`}
                          className="text-blue-600 hover:underline"
                        >
                          Job 변환 →
                        </Link>
                      </li>
                    ))}
                </ul>
              </div>
            )}
          </section>
        )}

        {phase === "completed" && session && (
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <p className="font-semibold">세션이 종료되었습니다.</p>
            <p className="mt-1 text-sm text-slate-600">총 {session.segment_count}개 구간</p>
            <div className="mt-4 flex flex-wrap gap-2">
              <Link
                href={`/sessions/${session.session_id}`}
                className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
              >
                세션 상세 보기
              </Link>
              <Link
                href="/sessions"
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                목록으로
              </Link>
            </div>
          </section>
        )}
      </div>
    </main>
  );
}

export default function SessionRecordPage() {
  return (
    <Suspense fallback={<SessionRecordFallback />}>
      <SessionRecordContent />
    </Suspense>
  );
}
