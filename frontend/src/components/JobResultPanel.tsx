"use client";

import Link from "next/link";
import { useState } from "react";

import {
  CLOUD_DEPLOY_DOWNLOAD_HINT,
  DOWNLOAD_LOADING_LABELS,
  DOWNLOAD_OPTIONS,
  LEGAL_DISCLAIMER,
  READY_DOWNLOAD_FORMATS,
  SUMMARY_OPTIONS,
} from "@/lib/constants";
import {
  apiDirectUrl,
  apiUrl,
  parseApiError,
  pollJobUntil,
  readJsonResponse,
} from "@/lib/api";
import {
  getPreviewSectionClassName,
  getPreviewSections,
  getPreviewText,
  isLegalScenarioJob,
  sectionHasContent,
} from "@/lib/job-preview";
import type { DownloadFormat, Job, SummaryType, SummarizeResponse } from "@/lib/types";

type JobResultPanelProps = {
  job: Job;
  onJobUpdated: (job: Job) => void;
};

export default function JobResultPanel({ job, onJobUpdated }: JobResultPanelProps) {
  const [summaryType, setSummaryType] = useState<SummaryType>(
    job.summary_type ?? "basic",
  );
  const [downloadFormat, setDownloadFormat] = useState<DownloadFormat>("docx");
  const [copiedSection, setCopiedSection] = useState<string | null>(null);
  const [isResummarizing, setIsResummarizing] = useState(false);
  const [isDownloading, setIsDownloading] = useState(false);
  const [processError, setProcessError] = useState("");
  const [downloadMessage, setDownloadMessage] = useState("");
  const [downloadError, setDownloadError] = useState("");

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

  const handleResummarize = async () => {
    if (!job.transcript) {
      return;
    }

    setProcessError("");
    setDownloadMessage("");
    setDownloadError("");
    setIsResummarizing(true);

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

      onJobUpdated(summarizeResult.data.job);

      const needsSummarizePolling =
        summarizeResult.data.accepted !== false &&
        (summarizeResult.data.accepted ||
          summarizeResult.data.job.status === "summarizing");

      if (needsSummarizePolling) {
        const completedSummaryJob = await pollJobUntil<Job>(job.job_id, {
          targetStatuses: ["completed"],
          timeoutMs:
            summaryType === "legal_scenario" ? 45 * 60 * 1000 : 15 * 60 * 1000,
          onProgress: (progressJob) => onJobUpdated(progressJob),
          failureMessage: "요약 생성에 실패했습니다.",
          timeoutMessage:
            summaryType === "legal_scenario"
              ? "법률 보고서 생성 시간이 초과되었습니다. 잠시 후 다시 시도하세요."
              : "요약 생성 시간이 초과되었습니다. 잠시 후 다시 시도하세요.",
        });
        onJobUpdated(completedSummaryJob);
      }
    } catch (error) {
      if (error instanceof Error) {
        setProcessError(error.message);
      } else {
        setProcessError("요약 생성에 실패했습니다.");
      }
    } finally {
      setIsResummarizing(false);
    }
  };

  const handleDownload = async () => {
    if (job.status !== "completed" || !READY_DOWNLOAD_FORMATS.has(downloadFormat)) {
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
          // JSON이 아니면 기본 메시지
        }
        throw new Error(detail);
      }

      const blob = await response.blob();
      const baseName =
        job.original_filename?.replace(/\.[^/.]+$/, "") ||
        `job_${job.job_id.slice(0, 8)}`;
      const filename = `${baseName}.${downloadFormat}`;

      const objectUrl = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = objectUrl;
      anchor.download = filename;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(objectUrl);

      setDownloadMessage(`${filename} 다운로드가 시작되었습니다.`);
    } catch (error) {
      if (error instanceof Error) {
        setDownloadError(error.message);
      } else {
        setDownloadError("다운로드 중 오류가 발생했습니다.");
      }
    } finally {
      setIsDownloading(false);
    }
  };

  const canDownload =
    job.status === "completed" && READY_DOWNLOAD_FORMATS.has(downloadFormat);

  return (
    <div className="space-y-6">
      {job.status === "completed" && job.transcript && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          {isLegalScenarioJob(job) && (
            <div className="mb-4 rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm text-amber-950">
              {LEGAL_DISCLAIMER}
            </div>
          )}

          <h2 className="text-lg font-semibold">요약 방식 변경</h2>
          <p className="mt-1 text-sm text-slate-500">
            전사를 다시 하지 않고 요약 방식만 바꿔 재생성합니다.
          </p>

          <div className="mt-4 grid gap-2 sm:grid-cols-2">
            {SUMMARY_OPTIONS.map((option) => (
              <label
                key={option.value}
                className={`flex cursor-pointer items-start gap-3 rounded-xl border p-3 text-sm transition ${
                  summaryType === option.value
                    ? "border-blue-400 bg-blue-50"
                    : "border-slate-200 bg-slate-50 hover:border-slate-300"
                }`}
              >
                <input
                  type="radio"
                  name="summaryType"
                  value={option.value}
                  checked={summaryType === option.value}
                  onChange={() => setSummaryType(option.value)}
                  className="mt-1"
                />
                <span>
                  <span className="font-medium text-slate-800">{option.label}</span>
                  <span className="mt-0.5 block text-xs text-slate-500">
                    {option.description}
                  </span>
                </span>
              </label>
            ))}
          </div>

          <button
            type="button"
            onClick={() => void handleResummarize()}
            disabled={isResummarizing}
            className="mt-4 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-50 disabled:opacity-50"
          >
            {isResummarizing ? "요약 생성 중..." : "요약 다시 생성"}
          </button>

          {processError && (
            <div className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-700">
              {processError}
            </div>
          )}
        </div>
      )}

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold">결과 미리보기</h2>
        <p className="mt-1 text-sm text-slate-500">
          {isLegalScenarioJob(job)
            ? "확인된 사실(녹색)·추측 시나리오(보라)·면책(노랑)을 구분해 검토하세요."
            : "각 섹션을 복사해 다른 문서에 붙여넣을 수 있습니다."}
        </p>

        <div className="mt-4 space-y-4">
          {getPreviewSections(job).map((section) => {
            const previewText = getPreviewText(section.id, job);
            const hasContent = sectionHasContent(section.id, job);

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
                      onClick={() => void handleCopy(section.id, previewText)}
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
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold">문서 다운로드</h2>

        {CLOUD_DEPLOY_DOWNLOAD_HINT ? (
          <p className="mt-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
            {CLOUD_DEPLOY_DOWNLOAD_HINT}
          </p>
        ) : null}

        {job.status === "completed" && job.summary ? (
          <div className="mt-3 rounded-xl border border-emerald-200 bg-emerald-50/60 p-4">
            <p className="text-sm text-slate-700">
              연녹색·회색 템플릿으로 PPT 미리보기 후 PPTX를 다운로드할 수 있습니다.
            </p>
            <Link
              href={`/jobs/${job.job_id}/presentation`}
              className="mt-2 inline-flex items-center rounded-lg bg-emerald-700 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-800"
            >
              PPT 미리보기 열기
            </Link>
          </div>
        ) : null}

        <div className="mt-4 grid gap-2 sm:grid-cols-2">
          {DOWNLOAD_OPTIONS.map((option) => (
            <label
              key={option.value}
              className={`flex cursor-pointer items-center gap-3 rounded-xl border p-3 text-sm transition ${
                !option.ready
                  ? "cursor-not-allowed border-slate-200 bg-slate-50 opacity-60"
                  : downloadFormat === option.value
                    ? "border-blue-400 bg-blue-50"
                    : "border-slate-200 bg-slate-50 hover:border-slate-300"
              }`}
            >
              <input
                type="radio"
                name="downloadFormat"
                value={option.value}
                checked={downloadFormat === option.value}
                disabled={!option.ready}
                onChange={() => setDownloadFormat(option.value)}
              />
              <span>
                <span className="font-medium">{option.label}</span>
                {option.note && (
                  <span className="ml-1 text-xs text-slate-500">({option.note})</span>
                )}
              </span>
            </label>
          ))}
        </div>

        <button
          type="button"
          onClick={() => void handleDownload()}
          disabled={!canDownload || isDownloading}
          className="mt-5 w-full rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-500"
        >
          {isDownloading
            ? (DOWNLOAD_LOADING_LABELS[downloadFormat] ?? "다운로드 중...")
            : canDownload
              ? `${downloadFormat.toUpperCase()} 문서 다운로드`
              : "문서 다운로드 (변환 완료 후 가능)"}
        </button>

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
    </div>
  );
}
