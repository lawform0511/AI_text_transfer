"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import JobsTable from "@/components/JobsTable";
import {
  apiDirectUrl,
  apiUrl,
  describeApiTarget,
  parseApiError,
  pollJobUntil,
  readJsonResponse,
  wakeBackend,
} from "@/lib/api";
import {
  CLOUD_DEPLOY_DOWNLOAD_HINT,
  DOWNLOAD_LOADING_LABELS,
  DOWNLOAD_OPTIONS,
  LEGAL_DISCLAIMER,
  PROGRESS_STEPS,
  READY_DOWNLOAD_FORMATS,
  SUMMARY_OPTIONS,
} from "@/lib/constants";
import { formatDuration } from "@/lib/format";
import {
  getPreviewSectionClassName,
  getPreviewSections,
  getPreviewText,
  sectionHasContent,
} from "@/lib/job-preview";
import {
  describeSelectedFiles,
  inferSourceTypeFromFile,
  UPLOAD_ACCEPT,
  classifySelectedFiles,
  MAX_AUDIO_FILES,
  MAX_BATCH_FILES,
  MAX_VIDEO_FILES,
  type InputKind,
} from "@/lib/media";
import {
  canUseMicrophoneRecording,
  getMicrophoneBlockedHelp,
  getSupportedRecordingMime,
  recordingMimeToExtension,
} from "@/lib/recording";
import type {
  DownloadFormat,
  HealthResponse,
  Job,
  JobListItem,
  JobsListResponse,
  ProcessingStep,
  SourceType,
  SummaryType,
  TranscribeResponse,
  UploadResponse,
  SummarizeResponse,
} from "@/lib/types";

function getActiveProgressIndex(
  hasSelectedFiles: boolean,
  job: Job | null,
  processingStep: ProcessingStep,
): number {
  if (!hasSelectedFiles && !job) {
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
    case "completed":
      return 5;
    case "failed":
      return processingStep === "transcribing" ? 2 : 1;
    default:
      return 1;
  }
}

function getProcessingLabel(
  processingStep: ProcessingStep,
  inputKind: InputKind | null,
  summaryType?: string,
): string {
  if (processingStep === "uploading") {
    return "업로드 중...";
  }

  if (processingStep === "transcribing") {
    if (inputKind === "document") {
      return "텍스트 추출 중... (스캔 PDF OCR은 수 분 걸릴 수 있습니다)";
    }
    if (inputKind === "batch") {
      return "혼합 파일 변환 중... (OCR·전사는 수 분 걸릴 수 있습니다)";
    }
    return "음성·영상 텍스트 변환 중... (긴 파일은 수 분 걸릴 수 있습니다)";
  }

  if (processingStep === "summarizing") {
    if (summaryType === "legal_scenario") {
      return "법률 보고서 생성 중... (사실원장→법령→보고서, 수 분 걸릴 수 있습니다)";
    }
    return "GPT 요약 생성 중...";
  }

  return "변환 시작";
}

// --- 메인 페이지 ---

export default function Home() {
  const router = useRouter();
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [inputKind, setInputKind] = useState<InputKind | null>(null);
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
  const lastRecordingDurationRef = useRef<number | null>(null);

  const [fileSource, setFileSource] = useState<SourceType | null>(null);
  const [recentJobs, setRecentJobs] = useState<JobListItem[]>([]);
  const [recentJobsLoading, setRecentJobsLoading] = useState(false);
  const [summaryType, setSummaryType] = useState<SummaryType>("legal_scenario");
  const [downloadFormat, setDownloadFormat] = useState<DownloadFormat>("docx");

  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthLoading, setHealthLoading] = useState(false);
  const [healthError, setHealthError] = useState("");

  const recordingAllowed = canUseMicrophoneRecording();

  const isProcessing = processingStep !== "idle";
  const hasSelectedFiles = selectedFiles.length > 0;
  const activeProgressIndex = getActiveProgressIndex(hasSelectedFiles, job, processingStep);
  const selectedFile = selectedFiles[0] ?? null;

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

  useEffect(() => {
    void fetchRecentJobs();
  }, []);

  const handleStartRecording = async () => {
    setRecordError("");

    if (!canUseMicrophoneRecording()) {
      setRecordError(getMicrophoneBlockedHelp());
      return;
    }

    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      setRecordError(
        "이 브라우저에서는 녹음을 사용할 수 없습니다. Chrome 또는 Safari 최신 버전을 사용하세요.",
      );
      return;
    }

    const mimeType = getSupportedRecordingMime();
    if (!mimeType) {
      setRecordError("이 브라우저는 녹음 형식을 지원하지 않습니다. 파일 업로드를 사용하세요.");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;

      const recorder = new MediaRecorder(stream, { mimeType });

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

        setFileSource("browser_record");
        setInputKind("media");
        setSelectedFiles([recordedFile]);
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
    } catch (error) {
      const name = error instanceof DOMException ? error.name : "";
      if (name === "NotAllowedError" || name === "PermissionDeniedError") {
        setRecordError(
          "마이크 권한이 거부되었습니다. 브라우저 설정에서 이 사이트의 마이크를 허용한 뒤 다시 시도하세요.",
        );
      } else {
        setRecordError(getMicrophoneBlockedHelp());
      }
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
  };

  const handleStopRecording = () => {
    lastRecordingDurationRef.current = recordingSeconds;
    mediaRecorderRef.current?.stop();
    mediaRecorderRef.current = null;
    setIsRecording(false);
    stopRecordingTimer();
  };

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const fileList = event.target.files ? Array.from(event.target.files) : [];

    setProcessError("");
    setJob(null);
    setProcessingStep("idle");
    setDownloadMessage("");
    setDownloadError("");

    if (fileList.length === 0) {
      setSelectedFiles([]);
      setInputKind(null);
      setFileSource(null);
      lastRecordingDurationRef.current = null;
      return;
    }

    const classified = classifySelectedFiles(fileList);

    if (classified.kind === "invalid") {
      setSelectedFiles([]);
      setInputKind(null);
      setFileSource(null);
      setProcessError(classified.message);
      event.target.value = "";
      return;
    }

    if (classified.kind === "empty") {
      setSelectedFiles([]);
      setInputKind(null);
      setFileSource(null);
      lastRecordingDurationRef.current = null;
      return;
    }

    if (classified.kind === "document") {
      setInputKind("document");
      setFileSource("document_upload");
      setSelectedFiles(classified.files);
      lastRecordingDurationRef.current = null;
      return;
    }

    if (classified.kind === "batch") {
      setInputKind("batch");
      setFileSource("batch_upload");
      setSelectedFiles(classified.files);
      lastRecordingDurationRef.current = null;
      return;
    }

    if (classified.kind === "media") {
      setInputKind("media");
      setFileSource(inferSourceTypeFromFile(classified.files[0]));
      setSelectedFiles(classified.files);
      lastRecordingDurationRef.current = null;
    }
  };

  const handleStartConversion = async () => {
    setProcessError("");
    setJob(null);
    setDownloadMessage("");
    setDownloadError("");

    if (selectedFiles.length === 0) {
      setProcessError("업로드할 파일을 먼저 선택해주세요.");
      return;
    }

    try {
      // Render Free: 슬립 중인 api를 먼저 깨운 뒤 업로드
      setProcessingStep("uploading");
      await wakeBackend();

      let uploadData: UploadResponse;
      const usesExtract = inputKind === "document" || inputKind === "batch";

      if (inputKind === "document" || inputKind === "batch") {
        const formData = new FormData();
        for (const file of selectedFiles) {
          formData.append("files", file);
        }

        const uploadPath =
          inputKind === "batch" ? "/api/upload/batch" : "/api/upload/documents";

        const uploadResponse = await fetch(apiDirectUrl(uploadPath), {
          method: "POST",
          body: formData,
        });

        const uploadResult = await readJsonResponse<UploadResponse>(
          uploadResponse,
          "파일 업로드에 실패했습니다.",
        );
        if (!uploadResult.ok) {
          throw new Error(uploadResult.errorMessage ?? "파일 업로드에 실패했습니다.");
        }
        uploadData = uploadResult.data;
      } else {
        const formData = new FormData();
        formData.append("file", selectedFiles[0]);
        formData.append("source_type", fileSource ?? "file_upload");
        if (
          (fileSource ?? "file_upload") === "browser_record" &&
          lastRecordingDurationRef.current != null
        ) {
          formData.append(
            "recording_duration_sec",
            String(lastRecordingDurationRef.current),
          );
        }

        const uploadResponse = await fetch(apiDirectUrl("/api/upload"), {
          method: "POST",
          body: formData,
        });

        const uploadResult = await readJsonResponse<UploadResponse>(
          uploadResponse,
          "파일 업로드에 실패했습니다.",
        );
        if (!uploadResult.ok) {
          throw new Error(uploadResult.errorMessage ?? "파일 업로드에 실패했습니다.");
        }
        uploadData = uploadResult.data;
      }

      setJob(uploadData.job);

      setProcessingStep("transcribing");

      const textStepUrl = apiDirectUrl(
        usesExtract
          ? `/api/jobs/${uploadData.job.job_id}/extract`
          : `/api/jobs/${uploadData.job.job_id}/transcribe`,
      );

      const textStepResponse = await fetch(textStepUrl, { method: "POST" });
      const textStepResult = await readJsonResponse<TranscribeResponse>(
        textStepResponse,
        usesExtract
          ? "파일 텍스트 추출·변환에 실패했습니다."
          : "텍스트 변환에 실패했습니다.",
      );

      if (!textStepResult.ok) {
        throw new Error(
          textStepResult.errorMessage ??
            (usesExtract
              ? "파일 텍스트 추출·변환에 실패했습니다."
              : "텍스트 변환에 실패했습니다."),
        );
      }

      setJob(textStepResult.data.job);

      const needsTextPolling =
        textStepResult.data.accepted !== false &&
        (textStepResult.data.accepted || textStepResult.data.job.status === "transcribing");

      if (needsTextPolling) {
        const pollMessages =
          inputKind === "batch"
            ? {
                failureMessage: "혼합 파일 변환에 실패했습니다.",
                timeoutMessage:
                  "혼합 파일 변환 시간이 초과되었습니다. OCR·전사는 수 분 걸릴 수 있습니다.",
              }
            : inputKind === "document"
            ? {
                failureMessage: "문서 텍스트 추출에 실패했습니다.",
                timeoutMessage:
                  "문서 텍스트 추출 시간이 초과되었습니다. 스캔 PDF OCR은 수 분 걸릴 수 있습니다.",
              }
            : {
                failureMessage: "음성·영상 텍스트 변환에 실패했습니다.",
                timeoutMessage:
                  "음성·영상 변환 시간이 초과되었습니다. 긴 파일은 수 분 걸릴 수 있습니다.",
              };

        const completedJob = await pollJobUntil<Job>(uploadData.job.job_id, {
          targetStatuses: ["transcribed", "completed", "summarizing"],
          onProgress: (progressJob) => setJob(progressJob),
          ...pollMessages,
        });
        setJob(completedJob);
      }

      setProcessingStep("summarizing");

      const summarizeResponse = await fetch(
        apiDirectUrl(`/api/jobs/${uploadData.job.job_id}/summarize`),
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ summary_type: summaryType }),
        },
      );

      const summarizeResult = await readJsonResponse<SummarizeResponse>(
        summarizeResponse,
        "GPT 요약 생성에 실패했습니다.",
      );

      if (!summarizeResult.ok) {
        throw new Error(summarizeResult.errorMessage ?? "GPT 요약 생성에 실패했습니다.");
      }

      // accepted 응답은 slim job — 기존 transcript 유지 후 폴링으로 갱신
      setJob((prev) =>
        prev
          ? { ...prev, ...summarizeResult.data.job, transcript: prev.transcript }
          : summarizeResult.data.job,
      );

      const needsSummarizePolling =
        summarizeResult.data.accepted !== false &&
        (summarizeResult.data.accepted ||
          summarizeResult.data.job.status === "summarizing");

      if (needsSummarizePolling) {
        const completedSummaryJob = await pollJobUntil<Job>(
          uploadData.job.job_id,
          {
            targetStatuses: ["completed"],
            timeoutMs:
              summaryType === "legal_scenario" ? 45 * 60 * 1000 : 15 * 60 * 1000,
            onProgress: (progressJob) => setJob(progressJob),
            failureMessage: "GPT 요약 생성에 실패했습니다.",
            timeoutMessage:
              summaryType === "legal_scenario"
                ? "법률 보고서 생성 시간이 초과되었습니다. 작업 이력에서 상태를 확인하거나 다시 시도하세요."
                : "요약 생성 시간이 초과되었습니다. 잠시 후 다시 시도하세요.",
          },
        );
        setJob(completedSummaryJob);
      }

      void fetchRecentJobs();
    } catch (error) {
      if (error instanceof TypeError) {
        setProcessError(
          error.message.includes("아직 응답하지 않습니다")
            ? error.message
            : `백엔드(${describeApiTarget()})에 연결할 수 없습니다. ` +
                `Render Free는 잠든 뒤 깨는 데 최대 1분 걸립니다. ` +
                `브라우저에서 ${describeApiTarget()}/health 를 연 뒤 다시 「변환 시작」을 누르세요.`,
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
      const response = await fetch(
        apiDirectUrl(`/api/jobs/${job.job_id}/summarize`),
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ summary_type: summaryType }),
        },
      );

      const summarizeResult = await readJsonResponse<SummarizeResponse>(
        response,
        "요약 생성에 실패했습니다.",
      );

      if (!summarizeResult.ok) {
        throw new Error(summarizeResult.errorMessage ?? "요약 생성에 실패했습니다.");
      }

      setJob(summarizeResult.data.job);

      const needsSummarizePolling =
        summarizeResult.data.accepted !== false &&
        (summarizeResult.data.accepted ||
          summarizeResult.data.job.status === "summarizing");

      if (needsSummarizePolling) {
        const completedSummaryJob = await pollJobUntil<Job>(job.job_id, {
          targetStatuses: ["completed"],
          timeoutMs:
            summaryType === "legal_scenario" ? 45 * 60 * 1000 : 15 * 60 * 1000,
          onProgress: (progressJob) => setJob(progressJob),
          failureMessage: "요약 생성에 실패했습니다.",
          timeoutMessage:
            summaryType === "legal_scenario"
              ? "법률 보고서 생성 시간이 초과되었습니다. 잠시 후 다시 시도하세요."
              : "요약 생성 시간이 초과되었습니다. 잠시 후 다시 시도하세요.",
        });
        setJob(completedSummaryJob);
      }
    } catch (error) {
      if (error instanceof TypeError) {
        setProcessError(`백엔드(${describeApiTarget()})에 연결할 수 없습니다.`);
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
      const useDirectApi = downloadFormat === "hwp" || downloadFormat === "pptx";
      const url = useDirectApi
        ? apiDirectUrl(`/api/jobs/${job.job_id}/download?format=${downloadFormat}`)
        : apiUrl(`/api/jobs/${job.job_id}/download?format=${downloadFormat}`);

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
        setDownloadError(`백엔드(${describeApiTarget()})에 연결할 수 없습니다.`);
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
    setSelectedFiles([]);
    setInputKind(null);
    setFileSource(null);
    setJob(null);
    setProcessError("");
    setProcessingStep("idle");
    setDownloadMessage("");
    setDownloadError("");
    lastRecordingDurationRef.current = null;
  };

  const removeSelectedFile = (index: number) => {
    setSelectedFiles((current) => {
      const next = current.filter((_, fileIndex) => fileIndex !== index);
      if (next.length === 0) {
        setInputKind(null);
        setFileSource(null);
      } else {
        const classified = classifySelectedFiles(next);
        if (classified.kind === "document") {
          setInputKind("document");
          setFileSource("document_upload");
        } else if (classified.kind === "batch") {
          setInputKind("batch");
          setFileSource("batch_upload");
        } else if (classified.kind === "media") {
          setInputKind("media");
          setFileSource(inferSourceTypeFromFile(classified.files[0]));
        } else {
          setInputKind(null);
          setFileSource(null);
        }
      }
      return next;
    });
    setJob(null);
    setProcessError("");
    setProcessingStep("idle");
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

  const fetchRecentJobs = async () => {
    setRecentJobsLoading(true);

    try {
      const response = await fetch(apiUrl("/api/jobs?limit=10"));
      if (!response.ok) {
        return;
      }

      const data: JobsListResponse = await response.json();
      setRecentJobs(data.jobs);
    } catch {
      // 목록 조회 실패는 메인 플로우를 막지 않는다.
    } finally {
      setRecentJobsLoading(false);
    }
  };

  const handleSelectRecentJob = (jobId: string) => {
    router.push(`/jobs/${jobId}`);
  };

  const checkBackendHealth = async () => {
    setHealthLoading(true);
    setHealthError("");
    setHealth(null);

    try {
      const response = await fetch(apiUrl("/health"));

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
          {/* <p className="text-sm font-semibold text-blue-600">AI_text_transfer</p> */}
          <h1 className="mt-2 text-2xl font-bold sm:text-3xl">
            AI 음성·영상·문서 변환 및 요약
          </h1>
          {/* <p className="mt-3 max-w-3xl text-sm text-slate-600 sm:text-base">
            변환 할 파일 업로드
          </p> */}
        </header>

        <div className="grid gap-6 lg:grid-cols-2">
          <section className="space-y-6">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold">1. 파일 선택 (음성·영상·문서)</h2>
              <p className="mt-1 text-sm text-slate-500">
                총 최대 {MAX_BATCH_FILES}개 · 음성 {MAX_AUDIO_FILES}개 · 영상{" "}
                {MAX_VIDEO_FILES}개 · PDF/DOCX 포함. 혼합 선택 가능. 단일
                음성·영상 1개 또는 앱 녹음도 지원합니다.
              </p>

              <label
                htmlFor="audio-file"
                className="mt-4 flex cursor-pointer flex-col justify-center rounded-xl border-2 border-slate-300 bg-slate-50 px-6 py-5 transition hover:border-blue-400 hover:bg-blue-50"
              >
                <span className="mt- text-sm font-medium text-slate-700">
                  파일 선택
                </span>
                <input
                  id="audio-file"
                  type="file"
                  multiple
                  accept={UPLOAD_ACCEPT}
                  onChange={handleFileChange}
                  disabled={isRecording}
                  className="mt-4 block w-full cursor-pointer rounded-lg border border-gray-300 bg-white p-3 text-sm text-gray-700 disabled:cursor-not-allowed disabled:opacity-50"
                />
              </label>

              <div className="mt-4 flex cursor-pointer flex-col justify-center rounded-xl border-2 border-slate-300 bg-slate-50 px-6 py-5 transition hover:border-blue-400 hover:bg-blue-50">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium text-slate-700">
                    직접 녹음하기 🎤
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
                      disabled={isProcessing || !recordingAllowed || inputKind === "document" || inputKind === "batch"}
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

                {/* <p className="mt-2 text-xs text-slate-500">
                  녹음을 정지하면 아래에 녹음 파일이 준비됩니다. 이후 &apos;변환 시작&apos;을 누르세요.
                  {recordingAllowed
                    ? " (LTE·외부에서는 ngrok 등 https 터널로 접속)"
                    : " (지금 주소는 http라 녹음 불가 — MOBILE_USAGE.txt 참고)"}
                </p> */}

                {!recordingAllowed && (
                  <p className="mt-2 rounded-lg bg-amber-50 p-2 text-xs text-amber-900">
                    {getMicrophoneBlockedHelp()}
                  </p>
                )}

                {recordError && (
                  <p className="mt-2 text-xs text-red-600">{recordError}</p>
                )}
              </div>

              {hasSelectedFiles && (
                <div className="mt-4 space-y-2 rounded-lg bg-blue-50 p-4 text-sm">
                  <div className="flex items-center justify-between gap-3">
                    <p className="font-medium text-blue-900">
                      {inputKind === "batch"
                        ? describeSelectedFiles(selectedFiles)
                        : inputKind === "document"
                          ? `선택된 문서 ${selectedFiles.length}개`
                          : "선택된 파일"}
                    </p>
                    <button
                      type="button"
                      onClick={clearFile}
                      disabled={isProcessing || isRecording}
                      className="shrink-0 rounded-md border border-blue-200 px-2 py-1 text-xs text-blue-700 hover:bg-blue-100 disabled:opacity-50"
                    >
                      전체 제거
                    </button>
                  </div>

                  <ul className="space-y-2">
                    {selectedFiles.map((file, index) => (
                      <li
                        key={`${file.name}-${file.size}-${index}`}
                        className="flex items-start justify-between gap-3 rounded-md bg-white/70 px-3 py-2"
                      >
                        <div>
                          <p className="font-medium text-blue-900">{file.name}</p>
                          <p className="mt-0.5 text-blue-700">
                            {(file.size / 1024 / 1024).toFixed(2)} MB
                          </p>
                        </div>
                        {(inputKind === "document" || inputKind === "batch") &&
                          selectedFiles.length > 1 && (
                          <button
                            type="button"
                            onClick={() => removeSelectedFile(index)}
                            disabled={isProcessing || isRecording}
                            className="shrink-0 rounded-md border border-blue-200 px-2 py-1 text-xs text-blue-700 hover:bg-blue-100 disabled:opacity-50"
                          >
                            제거
                          </button>
                        )}
                      </li>
                    ))}
                  </ul>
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

                {summaryType === "legal_scenario" && (
                  <div className="rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm text-amber-950">
                    {LEGAL_DISCLAIMER}
                  </div>
                )}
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
                    이미 추출·변환된 텍스트로 요약만 다시 만듭니다.
                  </p>
                </div>
              )}
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold">3. 다운로드 형식 선택</h2>
              {CLOUD_DEPLOY_DOWNLOAD_HINT ? (
                <p className="mt-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                  {CLOUD_DEPLOY_DOWNLOAD_HINT}
                </p>
              ) : null}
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
              disabled={isProcessing || !hasSelectedFiles || isRecording}
              className="w-full rounded-lg bg-black px-4 py-3 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:bg-gray-400"
            >
              {getProcessingLabel(processingStep, inputKind, summaryType)}
            </button>

            {processError && (
              <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
                {processError}
              </div>
            )}

            {job && job.status === "completed" && (
              <div className="rounded-lg bg-green-50 p-3 text-sm text-green-700">
                텍스트 추출·변환 및 요약이 완료되었습니다. (모델: {job.summary_model})
              </div>
            )}
          </section>

          <section className="space-y-6">
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold">변환 진행 상태</h2>
              {job && (
                <p className="mt-1 text-xs text-slate-500">
                  현재 상태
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
                {job?.summary_type === "legal_scenario"
                  ? "법률 시나리오는 확인된 사실·추측·면책을 구분해 표시합니다."
                  : "텍스트 변환 결과와 AI 요약 결과가 아래에 표시됩니다."}
              </p>

              <div className="mt-4 space-y-4">
                {getPreviewSections(job).map((section) => {
                  const previewText = getPreviewText(section.id, job);
                  const hasContent = !!job && sectionHasContent(section.id, job);

                  return (
                  <div
                    key={section.id}
                    className={`rounded-xl border p-4 ${getPreviewSectionClassName(section.id)}`}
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
                      ? (DOWNLOAD_LOADING_LABELS[downloadFormat] ?? "다운로드 중...")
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

        <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
          <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between">
            <div>
              <h2 className="text-lg font-semibold">최근 작업</h2>
              <p className="mt-1 text-sm text-slate-500">
                최근 10건입니다. 항목을 탭하면 상세 페이지에서 결과를 확인할 수 있습니다.
              </p>
            </div>
            <div className="flex shrink-0 gap-2">
              <Link
                href="/jobs"
                className="rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
              >
                전체 이력 보기
              </Link>
              <button
                type="button"
                onClick={() => void fetchRecentJobs()}
                disabled={recentJobsLoading}
                className="rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-600 transition hover:bg-slate-50 disabled:opacity-50"
              >
                {recentJobsLoading ? "불러오는 중..." : "새로고침"}
              </button>
            </div>
          </div>

          {recentJobs.length === 0 ? (
            <p className="mt-4 text-sm text-slate-400">
              {recentJobsLoading ? "작업 목록을 불러오는 중..." : "아직 저장된 작업이 없습니다."}
            </p>
          ) : (
            <div className="mt-4">
              <JobsTable jobs={recentJobs} onRowClick={handleSelectRecentJob} />
            </div>
          )}
        </section>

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
