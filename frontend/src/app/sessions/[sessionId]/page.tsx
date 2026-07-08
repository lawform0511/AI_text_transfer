"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { fetchSession } from "@/lib/session-api";
import { formatDateTimeShort } from "@/lib/format";
import { formatRecordingSeconds } from "@/lib/recording";
import {
  segmentEndReasonLabel,
  SESSION_STATUS_LABELS,
  SESSION_TYPE_LABELS,
  type MeetingSession,
} from "@/lib/sessions";

export default function SessionDetailPage() {
  const params = useParams();
  const sessionId = typeof params.sessionId === "string" ? params.sessionId : "";

  const [session, setSession] = useState<MeetingSession | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!sessionId) return;

    void (async () => {
      try {
        const data = await fetchSession(sessionId);
        setSession(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "세션을 불러오지 못했습니다.");
      } finally {
        setLoading(false);
      }
    })();
  }, [sessionId]);

  return (
    <main className="min-h-screen bg-slate-100 px-4 py-8 text-slate-900 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-3xl space-y-6">
        <header className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <Link href="/sessions" className="text-sm font-medium text-blue-600 hover:text-blue-800">
            ← 세션 목록
          </Link>
          {loading && <p className="mt-4 text-sm text-slate-400">불러오는 중...</p>}
          {error && <p className="mt-4 text-sm text-red-600">{error}</p>}
          {session && (
            <div className="mt-4">
              <h1 className="text-2xl font-bold">{session.title}</h1>
              <p className="mt-2 text-sm text-slate-600">
                {SESSION_TYPE_LABELS[session.session_type]} ·{" "}
                {SESSION_STATUS_LABELS[session.status]} · 구간 {session.segment_count}개
              </p>
              <p className="mt-1 text-xs text-slate-500">
                생성 {formatDateTimeShort(session.created_at)}
                {session.completed_at
                  ? ` · 종료 ${formatDateTimeShort(session.completed_at)}`
                  : ""}
              </p>
              {session.status === "recording" && (
                <Link
                  href={`/sessions/record?sessionId=${session.session_id}`}
                  className="mt-4 inline-block rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
                >
                  녹음 이어하기
                </Link>
              )}
            </div>
          )}
        </header>

        {session?.segments && session.segments.length > 0 && (
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-lg font-semibold">구간 목록</h2>
            <ul className="mt-4 space-y-3">
              {[...session.segments]
                .sort((a, b) => a.seq - b.seq)
                .map((segment) => (
                  <li
                    key={segment.segment_id}
                    className="rounded-xl border border-slate-200 bg-slate-50 p-4"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="font-medium">구간 #{segment.seq}</p>
                      <span className="text-xs text-slate-500">
                        {segmentEndReasonLabel(segment.end_reason, session.segment_slice_minutes)}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-500">
                      녹음{" "}
                      {segment.recording_duration_sec != null
                        ? formatRecordingSeconds(segment.recording_duration_sec)
                        : "-"}{" "}
                      · {formatDateTimeShort(segment.ended_at)}
                    </p>
                    <Link
                      href={`/jobs/${segment.job_id}`}
                      className="mt-2 inline-block text-sm font-medium text-blue-600 hover:underline"
                    >
                      Job #{segment.job_id.slice(0, 8)}… 변환·요약 →
                    </Link>
                  </li>
                ))}
            </ul>
          </section>
        )}

        {session && session.segment_count === 0 && (
          <p className="text-sm text-slate-400">아직 업로드된 구간이 없습니다.</p>
        )}
      </div>
    </main>
  );
}
