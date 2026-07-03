"use client";

import { useEffect, useRef, useState } from "react";

// --- 타입 정의 ---

type HealthResponse = {
  status: string;
  service: string;
};

type SummaryType =
  | "basic"
  | "meeting"
  | "decision"
  | "presentation";

type DownloadFormat = "docx" | "pptx" | "hwpx" | "hwp";

type JobStatus =
  | "uploaded"
  | "transcribing"
  | "transcribed"
  | "summarizing"
  | "generating_documents"
  | "completed"
  | "failed";

type Job = {
  job_id: string;
  status: JobStatus;
  original_filename: string;
  saved_filename: string;
  saved_path: string;
  file_extension: string;
  content_type: string | null;
  size: number;
  created_at: string;
  updated_at: string;
  error_message: string | null;
  transcript: string | null;
  transcript_path: string | null;
  transcript_completed_at: string | null;
  dialogue: string | null;
  dialogue_path: string | null;
  summary_type: SummaryType | null;
  summary: string | null;
  decisions: string[];
  tasks: string[];
  assignees: string[];
  summary_path: string | null;
  summary_completed_at: string | null;
  summary_model: string | null;
};

type UploadResponse = {
  message: string;
  job: Job;
};

type TranscribeResponse = {
  message: string;
  job: Job;
};

type SummarizeResponse = {
  message: string;
  job: Job;
};

type ProcessingStep = "idle" | "uploading" | "transcribing" | "summarizing";

// --- 선택 옵션 목록 ---

const SUMMARY_OPTIONS: { value: SummaryType; label: string; description: string }[] = [
  {
    value: "basic",
    label: "기본 요약",
    description: "핵심 내용을 짧게 정리합니다.",
  },
  {
    value: "meeting",
    label: "회의록 형식",
    description: "참석자, 안건, 논의 내용 형태로 정리합니다.",
  },
  {
    value: "decision",
    label: "결정사항/할일 중심",
    description: "결정된 내용과 후속 할 일을 중심으로 정리합니다.",
  },
  {
    value: "presentation",
    label: "발표자료 형식",
    description: "슬라이드에 적합한 구조로 정리합니다.",
  },
];

const DOWNLOAD_OPTIONS: {
  value: DownloadFormat;
  label: string;
  ready: boolean;
  note?: string;
}[] = [
  { value: "docx", label: "DOCX", ready: true },
  { value: "pptx", label: "PPTX", ready: true },
  { value: "hwp", label: "HWP", ready: true },
  { value: "hwpx", label: "HWPX", ready: false, note: "한글 2014+" },
];

const READY_DOWNLOAD_FORMATS = new Set(
  DOWNLOAD_OPTIONS.filter((option) => option.ready).map((option) => option.value),
);

const PROGRESS_STEPS = [
  { id: "wait", label: "파일 대기" },
  { id: "upload", label: "업로드" },
  { id: "transcribe", label: "텍스트 변환" },
  { id: "summarize", label: "요약 생성" },
  { id: "document", label: "문서 생성" },
] as const;

const PREVIEW_SECTIONS = [
  { id: "dialogue", title: "화자별 대화 (AI 추정)", jobKey: "dialogue" as const },
  { id: "fullText", title: "전체 텍스트", jobKey: "transcript" as const },
  { id: "summary", title: "요약", jobKey: null },
  { id: "decisions", title: "결정사항", jobKey: null },
  { id: "tasks", title: "할 일", jobKey: null },
  { id: "assignees", title: "담당자", jobKey: null },
] as const;

function getSupportedRecordingMime(): string {
  if (typeof MediaRecorder === "undefined") {
    return "";
  }

  const candidates = ["audio/webm", "audio/mp4", "audio/ogg"];
  return candidates.find((mime) => MediaRecorder.isTypeSupported(mime)) || "";
}

function recordingMimeToExtension(mime: string): string {
  if (mime.includes("webm")) return "webm";
  if (mime.includes("mp4")) return "mp4";
  if (mime.includes("ogg")) return "ogg";
  if (mime.includes("mpeg")) return "mp3";
  return "webm";
}

function formatDuration(totalSeconds: number): string {
  const minutes = Math.floor(totalSeconds / 60)
    .toString()
    .padStart(2, "0");
  const seconds = (totalSeconds % 60).toString().padStart(2, "0");
  return `${minutes}:${seconds}`;
}

function getApiBaseUrl(): string {
  if (typeof window !== "undefined") {
    const { hostname } = window.location;

    // IP/사내망으로 접속하면 같은 PC의 백엔드(8000)로 연결
    if (hostname !== "localhost" && hostname !== "127.0.0.1") {
      return `http://${hostname}:8000`;
    }
  }

  return process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
}

function parseApiError(data: unknown, fallback: string): string {
  if (
    typeof data === "object" &&
    data !== null &&
    "detail" in data &&
    typeof (data as { detail: unknown }).detail === "string"
  ) {
    return (data as { detail: string }).detail;
  }

  return fallback;
}

function getActiveProgressIndex(
  selectedFile: File | null,
  job: Job | null,
  processingStep: ProcessingStep,
): number {
  if (!selectedFile && !job) {
    return 0;
  }

  if (!job) {
    return processingStep === "uploading" ? 1 : 1;
  }

  switch (job.status) {
    case "uploaded":
      return processingStep === "transcribing" ? 2 : 2;
    case "transcribing":
      return 2;
    case "transcribed":
      return processingStep === "summarizing" ? 3 : 3;
    case "summarizing":
      return 3;
    case "generating_documents":
      return 4;
    case "completed":
      return 5;
    case "failed":
      return processingStep === "transcribing" ? 2 : 1;
    default:
      return 1;
  }
}

function formatList(items: string[] | null | undefined, emptyText: string): string {
  if (!items || items.length === 0) {
    return emptyText;
  }

  return items.map((item) => `- ${item}`).join("\n");
}

function getPreviewText(sectionId: string, job: Job | null): string {
  if (!job) {
    return "아직 결과가 없습니다.";
  }

  switch (sectionId) {
    case "dialogue":
      return job.dialogue || "화자 구분 결과가 아직 없습니다.";
    case "fullText":
      return job.transcript || "텍스트 변환 중이거나 아직 결과가 없습니다.";
    case "summary":
      return job.summary || "GPT 요약 결과가 아직 없습니다.";
    case "decisions":
      return formatList(job.decisions, "추출된 결정사항이 없습니다.");
    case "tasks":
      return formatList(job.tasks, "추출된 할 일이 없습니다.");
    case "assignees":
      return formatList(job.assignees, "추출된 담당자 정보가 없습니다.");
    default:
      return "아직 결과가 없습니다.";
  }
}

function getProcessingLabel(processingStep: ProcessingStep): string {
  if (processingStep === "uploading") {
    return "업로드 중...";
  }

  if (processingStep === "transcribing") {
    return "텍스트 변환 중...";
  }

  if (processingStep === "summarizing") {
    return "GPT 요약 생성 중...";
  }

  return "변환 시작";
}

// --- 메인 페이지 ---

export default function Home() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [job, setJob] = useState<Job | null>(null);
  const [processingStep, setProcessingStep] = useState<ProcessingStep>("idle");
  const [processError, setProcessError] = useState("");

  const [isDownloading, setIsDownloading] = useState(false);
  const [downloadMessage, setDownloadMessage] = useState("");
  const [downloadError, setDownloadError] = useState("");

  const [isRecording, setIsRecording] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [recordError, setRecordError] = useState("");

  const [copiedSection, setCopiedSection] = useState<string | null>(null);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const recordedChunksRef = useRef<Blob[]>([]);
  const streamRef = useRef<MediaStream | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const [summaryType, setSummaryType] = useState<SummaryType>("basic");
  const [downloadFormat, setDownloadFormat] = useState<DownloadFormat>("docx");

  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthLoading, setHealthLoading] = useState(false);
  const [healthError, setHealthError] = useState("");

  const isProcessing = processingStep !== "idle";
  const activeProgressIndex = getActiveProgressIndex(selectedFile, job, processingStep);

  const stopRecordingTimer = () => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
  };

  // 컴포넌트가 사라질 때 녹음/타이머/마이크를 정리한다.
  useEffect(() => {
    return () => {
      stopRecordingTimer();
      streamRef.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  const handleStartRecording = async () => {
    setRecordError("");

    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      setRecordError(
        "이 브라우저에서는 녹음을 사용할 수 없습니다. (마이크 녹음은 localhost 또는 https에서만 가능)",
      );
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      const mimeType = getSupportedRecordingMime();
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);

      recordedChunksRef.current = [];

      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          recordedChunksRef.current.push(event.data);
        }
      };

      recorder.onstop = () => {
        const type = recorder.mimeType || mimeType || "audio/webm";
        const blob = new Blob(recordedChunksRef.current, { type });
        const extension = recordingMimeToExtension(type);
        const filename = `recording_${Date.now()}.${extension}`;
        const recordedFile = new File([blob], filename, { type });

        streamRef.current?.getTracks().forEach((track) => track.stop());
        streamRef.current = null;

        setSelectedFile(recordedFile);
        setJob(null);
        setProcessError("");
        setProcessingStep("idle");
        setDownloadMessage("");
        setDownloadError("");
      };

      recorder.start();
      mediaRecorderRef.current = recorder;

      setIsRecording(true);
      setRecordingSeconds(0);
      stopRecordingTimer();
      timerRef.current = setInterval(() => {
        setRecordingSeconds((prev) => prev + 1);
      }, 1000);
    } catch {
      setRecordError(
        "마이크에 접근할 수 없습니다. 마이크 권한을 허용했는지 확인하세요. (IP 접속 시에는 녹음이 차단됩니다)",
      );
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
  };

  const handleStopRecording = () => {
    mediaRecorderRef.current?.stop();
    mediaRecorderRef.current = null;
    setIsRecording(false);
    stopRecordingTimer();
  };

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];

    setProcessError("");
    setJob(null);
    setProcessingStep("idle");
    setDownloadMessage("");
    setDownloadError("");

    if (!file) {
      setSelectedFile(null);
      return;
    }

    setSelectedFile(file);
  };

  const handleStartConversion = async () => {
    setProcessError("");
    setJob(null);
    setDownloadMessage("");
    setDownloadError("");

    if (!selectedFile) {
      setProcessError("업로드할 파일을 먼저 선택해주세요.");
      return;
    }

    const apiBaseUrl = getApiBaseUrl();

    if (!apiBaseUrl) {
      setProcessError("백엔드 API 주소를 찾을 수 없습니다.");
      return;
    }

    const formData = new FormData();
    formData.append("file", selectedFile);

    try {
      setProcessingStep("uploading");

      const uploadResponse = await fetch(`${apiBaseUrl}/api/upload`, {
        method: "POST",
        body: formData,
      });

      const uploadData: UploadResponse = await uploadResponse.json();

      if (!uploadResponse.ok) {
        throw new Error(parseApiError(uploadData, "파일 업로드에 실패했습니다."));
      }

      setJob(uploadData.job);

      setProcessingStep("transcribing");

      const transcribeResponse = await fetch(
        `${apiBaseUrl}/api/jobs/${uploadData.job.job_id}/transcribe`,
        { method: "POST" },
      );

      const transcribeData: TranscribeResponse = await transcribeResponse.json();

      if (!transcribeResponse.ok) {
        throw new Error(parseApiError(transcribeData, "텍스트 변환에 실패했습니다."));
      }

      setJob(transcribeData.job);

      setProcessingStep("summarizing");

      const summarizeResponse = await fetch(
        `${apiBaseUrl}/api/jobs/${uploadData.job.job_id}/summarize`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ summary_type: summaryType }),
        },
      );

      const summarizeData: SummarizeResponse = await summarizeResponse.json();

      if (!summarizeResponse.ok) {
        throw new Error(parseApiError(summarizeData, "GPT 요약 생성에 실패했습니다."));
      }

      setJob(summarizeData.job);
    } catch (error) {
      if (error instanceof TypeError) {
        setProcessError(
          `백엔드(${getApiBaseUrl()})에 연결할 수 없습니다. 백엔드를 0.0.0.0:8000으로 실행했는지 확인하세요.`,
        );
      } else if (error instanceof Error) {
        setProcessError(error.message);
      } else {
        setProcessError("알 수 없는 오류가 발생했습니다.");
      }
    } finally {
      setProcessingStep("idle");
    }
  };

  const handleResummarize = async () => {
    if (!job || !job.transcript) {
      return;
    }

    setProcessError("");
    setDownloadMessage("");
    setDownloadError("");
    setProcessingStep("summarizing");

    try {
      const apiBaseUrl = getApiBaseUrl();

      const response = await fetch(
        `${apiBaseUrl}/api/jobs/${job.job_id}/summarize`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ summary_type: summaryType }),
        },
      );

      const data: SummarizeResponse = await response.json();

      if (!response.ok) {
        throw new Error(parseApiError(data, "요약 생성에 실패했습니다."));
      }

      setJob(data.job);
    } catch (error) {
      if (error instanceof TypeError) {
        setProcessError(`백엔드(${getApiBaseUrl()})에 연결할 수 없습니다.`);
      } else if (error instanceof Error) {
        setProcessError(error.message);
      } else {
        setProcessError("알 수 없는 오류가 발생했습니다.");
      }
    } finally {
      setProcessingStep("idle");
    }
  };

  const handleDownload = async () => {
    if (!job || job.status !== "completed") {
      return;
    }

    if (!READY_DOWNLOAD_FORMATS.has(downloadFormat)) {
      return;
    }

    setDownloadMessage("");
    setDownloadError("");
    setIsDownloading(true);

    try {
      const apiBaseUrl = getApiBaseUrl();
      const url = `${apiBaseUrl}/api/jobs/${job.job_id}/download?format=${downloadFormat}`;

      const response = await fetch(url);

      if (!response.ok) {
        let detail = "문서 다운로드에 실패했습니다.";
        try {
          detail = parseApiError(await response.json(), detail);
        } catch {
          // 응답 본문이 JSON이 아니면 기본 메시지 사용
        }
        throw new Error(detail);
      }

      const blob = await response.blob();

      const baseName =
        job.original_filename?.replace(/\.[^/.]+$/, "") ||
        selectedFile?.name.replace(/\.[^/.]+$/, "") ||
        "result";
      const filename = `${baseName}.${downloadFormat}`;

      const blobUrl = window.URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = blobUrl;
      anchor.download = filename;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      window.URL.revokeObjectURL(blobUrl);

      setDownloadMessage(`다운로드 완료: ${filename}`);
    } catch (error) {
      if (error instanceof TypeError) {
        setDownloadError(`백엔드(${getApiBaseUrl()})에 연결할 수 없습니다.`);
      } else if (error instanceof Error) {
        setDownloadError(error.message);
      } else {
        setDownloadError("다운로드 중 오류가 발생했습니다.");
      }
    } finally {
      setIsDownloading(false);
    }
  };

  const clearFile = () => {
    setSelectedFile(null);
    setJob(null);
    setProcessError("");
    setProcessingStep("idle");
    setDownloadMessage("");
    setDownloadError("");
  };

  const handleCopy = async (sectionId: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedSection(sectionId);
      setTimeout(() => {
        setCopiedSection((current) => (current === sectionId ? null : current));
      }, 1500);
    } catch {
      // 클립보드 접근이 막히면 조용히 무시한다.
    }
  };

  const checkBackendHealth = async () => {
    setHealthLoading(true);
    setHealthError("");
    setHealth(null);

    try {
      const apiBaseUrl = getApiBaseUrl();

      if (!apiBaseUrl) {
        throw new Error("백엔드 API 주소를 찾을 수 없습니다.");
      }

      const response = await fetch(`${apiBaseUrl}/health`);

      if (!response.ok) {
        throw new Error(`API 요청 실패: ${response.status}`);
      }

      const data: HealthResponse = await response.json();
      setHealth(data);
    } catch (error) {
      if (error instanceof Error) {
        setHealthError(error.message);
      } else {
        setHealthError("알 수 없는 오류가 발생했습니다.");
      }
    } finally {
      setHealthLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-slate-100 px-4 py-8 text-slate-900 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl space-y-6">
        <header className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <p className="text-sm font-semibold text-blue-600">AI_text_transfer</p>
          <h1 className="mt-2 text-2xl font-bold sm:text-3xl">
            AI 음성 텍스트 변환 및 문서 생성
          </h1>
          <p className="mt-3 max-w-3xl text-sm text-slate-600 sm:text-base">
            음성 파일을 업로드하면 텍스트 변환, 요약, 결정사항, 할 일, 담당자 추출 후
            문서로 다운로드할 수 있습니다.
          </p>
        </header>

        <div className="grid gap-6 lg:grid-cols-2">
          <section className="space-y-6">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold">1. 음성 파일 선택</h2>
              <p className="mt-1 text-sm text-slate-500">
                mp3, wav, m4a 등 음성 파일을 선택하세요.
              </p>

              <label
                htmlFor="audio-file"
                className="mt-4 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 px-6 py-10 transition hover:border-blue-400 hover:bg-blue-50"
              >
                <span className="text-3xl">🎙️</span>
                <span className="mt-3 text-sm font-medium text-slate-700">
                  클릭하여 파일 선택
                </span>
                <input
                  id="audio-file"
                  type="file"
                  accept=".flac,.m4a,.mp3,.mp4,.mpeg,.mpga,.oga,.ogg,.wav,.webm,audio/*"
                  onChange={handleFileChange}
                  disabled={isRecording}
                  className="mt-4 block w-full cursor-pointer rounded-lg border border-gray-300 bg-white p-3 text-sm text-gray-700 disabled:cursor-not-allowed disabled:opacity-50"
                />
              </label>

              <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-4">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium text-slate-700">
                    또는 직접 녹음하기
                  </span>
                  {isRecording && (
                    <span className="flex items-center gap-2 text-sm font-semibold text-red-600">
                      <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-red-600" />
                      {formatDuration(recordingSeconds)}
                    </span>
                  )}
                </div>

                <div className="mt-3">
                  {!isRecording ? (
                    <button
                      type="button"
                      onClick={handleStartRecording}
                      disabled={isProcessing}
                      className="w-full rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-red-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                    >
                      ● 녹음 시작
                    </button>
                  ) : (
                    <button
                      type="button"
                      onClick={handleStopRecording}
                      className="w-full rounded-lg bg-slate-800 px-4 py-2 text-sm font-semibold text-white transition hover:bg-slate-900"
                    >
                      ■ 녹음 정지 (파일 만들기)
                    </button>
                  )}
                </div>

                <p className="mt-2 text-xs text-slate-500">
                  녹음을 정지하면 아래에 녹음 파일이 준비됩니다. 이후 &apos;변환 시작&apos;을 누르세요.
                  (마이크 녹음은 localhost 또는 https에서만 동작합니다.)
                </p>

                {recordError && (
                  <p className="mt-2 text-xs text-red-600">{recordError}</p>
                )}
              </div>

              {selectedFile && (
                <div className="mt-4 flex items-start justify-between gap-3 rounded-lg bg-blue-50 p-4 text-sm">
                  <div>
                    <p className="font-medium text-blue-900">{selectedFile.name}</p>
                    <p className="mt-1 text-blue-700">
                      {(selectedFile.size / 1024 / 1024).toFixed(2)} MB
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={clearFile}
                    disabled={isProcessing || isRecording}
                    className="shrink-0 rounded-md border border-blue-200 px-2 py-1 text-xs text-blue-700 hover:bg-blue-100 disabled:opacity-50"
                  >
                    제거
                  </button>
                </div>
              )}
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold">2. 요약 방식 선택</h2>
              <div className="mt-4 space-y-2">
                {SUMMARY_OPTIONS.map((option) => (
                  <label
                    key={option.value}
                    className={`flex cursor-pointer items-start gap-3 rounded-xl border p-4 transition ${
                      summaryType === option.value
                        ? "border-blue-500 bg-blue-50"
                        : "border-slate-200 hover:border-slate-300"
                    }`}
                  >
                    <input
                      type="radio"
                      name="summary-type"
                      value={option.value}
                      checked={summaryType === option.value}
                      onChange={() => setSummaryType(option.value)}
                      className="mt-1"
                    />
                    <span>
                      <span className="block font-medium">{option.label}</span>
                      <span className="mt-0.5 block text-sm text-slate-500">
                        {option.description}
                      </span>
                    </span>
                  </label>
                ))}
              </div>

              {job && job.transcript && (
                <div className="mt-4 border-t border-slate-100 pt-4">
                  <button
                    type="button"
                    onClick={handleResummarize}
                    disabled={isProcessing}
                    className="w-full rounded-lg border border-blue-300 bg-blue-50 px-4 py-2 text-sm font-semibold text-blue-700 transition hover:bg-blue-100 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {processingStep === "summarizing"
                      ? "다시 요약하는 중..."
                      : "선택한 방식으로 다시 요약"}
                  </button>
                  <p className="mt-2 text-xs text-slate-500">
                    이미 변환된 텍스트로 요약만 다시 만듭니다. (음성 변환 없이 빠르게)
                  </p>
                </div>
              )}
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold">3. 다운로드 형식 선택</h2>
              <div className="mt-4 grid grid-cols-2 gap-3">
                {DOWNLOAD_OPTIONS.map((option) => (
                  <label
                    key={option.value}
                    className={`relative flex cursor-pointer flex-col items-center rounded-xl border p-4 text-center transition ${
                      !option.ready
                        ? "cursor-not-allowed border-slate-200 bg-slate-50 opacity-70"
                        : downloadFormat === option.value
                          ? "border-blue-500 bg-blue-50"
                          : "border-slate-200 hover:border-slate-300"
                    }`}
                  >
                    <input
                      type="radio"
                      name="download-format"
                      value={option.value}
                      checked={downloadFormat === option.value}
                      disabled={!option.ready}
                      onChange={() => setDownloadFormat(option.value)}
                      className="sr-only"
                    />
                    <span className="font-semibold">{option.label}</span>
                    {!option.ready && (
                      <span className="mt-1 rounded-full bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-800">
                        {option.note ?? "준비중"}
                      </span>
                    )}
                  </label>
                ))}
              </div>
            </div>

            <button
              type="button"
              onClick={handleStartConversion}
              disabled={isProcessing || !selectedFile || isRecording}
              className="w-full rounded-lg bg-black px-4 py-3 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:bg-gray-400"
            >
              {getProcessingLabel(processingStep)}
            </button>

            {processError && (
              <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
                {processError}
              </div>
            )}

            {job && job.status === "completed" && (
              <div className="rounded-lg bg-green-50 p-3 text-sm text-green-700">
                GPT 텍스트 변환 및 요약이 완료되었습니다. (모델: {job.summary_model})
              </div>
            )}
          </section>

          <section className="space-y-6">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold">변환 진행 상태</h2>
              {job && (
                <p className="mt-1 text-xs text-slate-500">
                  현재 상태: <span className="font-medium">{job.status}</span>
                </p>
              )}
              <ol className="mt-5 space-y-3">
                {PROGRESS_STEPS.map((step, index) => {
                  const isDone = index < activeProgressIndex;
                  const isCurrent =
                    index === activeProgressIndex && activeProgressIndex < PROGRESS_STEPS.length;

                  return (
                    <li
                      key={step.id}
                      className={`flex items-center gap-3 rounded-lg border px-4 py-3 text-sm ${
                        isCurrent
                          ? "border-blue-300 bg-blue-50 font-medium text-blue-900"
                          : isDone
                            ? "border-green-200 bg-green-50 text-green-800"
                            : "border-slate-200 bg-slate-50 text-slate-500"
                      }`}
                    >
                      <span
                        className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                          isCurrent
                            ? "bg-blue-600 text-white"
                            : isDone
                              ? "bg-green-600 text-white"
                              : "bg-slate-300 text-slate-600"
                        }`}
                      >
                        {isDone ? "✓" : index + 1}
                      </span>
                      <span>{step.label}</span>
                      {isCurrent && isProcessing && (
                        <span className="ml-auto text-xs text-blue-600">진행 중</span>
                      )}
                    </li>
                  );
                })}
              </ol>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold">결과 미리보기</h2>
              <p className="mt-1 text-sm text-slate-500">
                텍스트 변환 결과와 AI 요약 결과가 아래에 표시됩니다.
              </p>

              <div className="mt-4 space-y-4">
                {PREVIEW_SECTIONS.map((section) => {
                  const previewText = getPreviewText(section.id, job);
                  const hasContent =
                    !!job &&
                    ((section.id === "dialogue" && !!job.dialogue) ||
                      (section.id === "fullText" && !!job.transcript) ||
                      (section.id === "summary" && !!job.summary) ||
                      (section.id === "decisions" && job.decisions.length > 0) ||
                      (section.id === "tasks" && job.tasks.length > 0) ||
                      (section.id === "assignees" && job.assignees.length > 0));

                  return (
                  <div
                    key={section.id}
                    className="rounded-xl border border-slate-200 bg-slate-50 p-4"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <h3 className="text-sm font-semibold text-slate-800">
                        {section.title}
                      </h3>
                      {hasContent && (
                        <button
                          type="button"
                          onClick={() => handleCopy(section.id, previewText)}
                          className="shrink-0 rounded-md border border-slate-300 bg-white px-2 py-0.5 text-xs text-slate-600 transition hover:bg-slate-100"
                        >
                          {copiedSection === section.id ? "복사됨" : "복사"}
                        </button>
                      )}
                    </div>
                    <p
                      className={`mt-2 max-h-72 overflow-y-auto whitespace-pre-wrap text-sm ${
                        hasContent ? "text-slate-700" : "text-slate-400"
                      }`}
                    >
                      {previewText}
                    </p>
                  </div>
                  );
                })}
              </div>

              {(() => {
                const canDownload =
                  !!job &&
                  job.status === "completed" &&
                  READY_DOWNLOAD_FORMATS.has(downloadFormat);

                return (
                  <button
                    type="button"
                    onClick={handleDownload}
                    disabled={!canDownload || isDownloading}
                    className="mt-5 w-full rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-500"
                  >
                    {isDownloading
                      ? "다운로드 중..."
                      : canDownload
                        ? `${downloadFormat.toUpperCase()} 문서 다운로드`
                        : "문서 다운로드 (변환 완료 후 가능)"}
                  </button>
                );
              })()}

              {downloadMessage && (
                <div className="mt-3 rounded-lg bg-green-50 p-3 text-sm font-medium text-green-700">
                  {downloadMessage}
                </div>
              )}

              {downloadError && (
                <div className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-700">
                  {downloadError}
                </div>
              )}
            </div>
          </section>
        </div>

        <footer className="rounded-xl border border-dashed border-slate-300 bg-white p-4 text-xs text-slate-500">
          <div className="flex flex-wrap items-center gap-3">
            <span className="font-medium text-slate-600">개발자 확인</span>
            <button
              type="button"
              onClick={checkBackendHealth}
              disabled={healthLoading}
              className="rounded-md border border-slate-300 px-2 py-1 text-xs hover:bg-slate-50 disabled:opacity-50"
            >
              {healthLoading ? "확인 중..." : "/health 테스트"}
            </button>
            {health && (
              <span className="text-green-700">
                OK — {health.status} / {health.service}
              </span>
            )}
            {healthError && (
              <span className="text-red-600">오류 — {healthError}</span>
            )}
          </div>
        </footer>
      </div>
    </main>
  );
}
