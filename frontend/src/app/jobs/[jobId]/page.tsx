"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import JobResultPanel from "@/components/JobResultPanel";
import JobStatusBadge from "@/components/JobStatusBadge";
import { SOURCE_TYPE_LABELS, SUMMARY_OPTIONS } from "@/lib/constants";
import { apiUrl, parseApiError } from "@/lib/api";
import {
  formatDateTime,
  formatFileSize,
  formatRecordingDuration,
} from "@/lib/format";
import type { Job } from "@/lib/types";

export default function JobDetailPage() {
  const params = useParams<{ jobId: string }>();
  const jobId = params.jobId;

  const [job, setJob] = useState<Job | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchJob = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await fetch(apiUrl(`/api/jobs/${jobId}`));
      const data = await response.json();

      if (!response.ok) {
        throw new Error(parseApiError(data, "작업 정보를 불러오지 못했습니다."));
      }

      setJob(data as Job);
    } catch (err) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("작업 정보를 불러오지 못했습니다.");
      }
      setJob(null);
    } finally {
      setLoading(false);
    }
  }, [jobId]);

  useEffect(() => {
    void fetchJob();
  }, [fetchJob]);

  const summaryLabel =
    SUMMARY_OPTIONS.find((option) => option.value === job?.summary_type)?.label ??
    job?.summary_type ??
    "-";

  return (
    <main className="min-h-screen bg-slate-100 px-4 py-8 text-slate-900 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl space-y-6">
        <header className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <Link
                href="/jobs"
                className="text-sm font-medium text-blue-600 hover:text-blue-700"
              >
                ← 작업 이력
              </Link>
              <h1 className="mt-2 text-2xl font-bold break-all">
                {loading ? "불러오는 중..." : job?.original_filename ?? "작업 상세"}
              </h1>
              {job && (
                <div className="mt-3 flex flex-wrap items-center gap-2">
                  <JobStatusBadge status={job.status} />
                  <span className="text-sm text-slate-500">
                    {SOURCE_TYPE_LABELS[job.source_type]}
                  </span>
                </div>
              )}
            </div>
            <Link
              href="/"
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
            >
              새 변환
            </Link>
          </div>
        </header>

        {error && (
          <div className="rounded-2xl border border-red-200 bg-red-50 p-6 text-sm text-red-700">
            {error}
          </div>
        )}

        {job && (
          <>
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold">작업 정보</h2>
              <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
                <div>
                  <dt className="text-slate-500">작업 ID</dt>
                  <dd className="mt-0.5 font-mono text-xs text-slate-800 break-all">
                    {job.job_id}
                  </dd>
                </div>
                <div>
                  <dt className="text-slate-500">요약 방식</dt>
                  <dd className="mt-0.5 text-slate-800">{summaryLabel}</dd>
                </div>
                <div>
                  <dt className="text-slate-500">파일 크기</dt>
                  <dd className="mt-0.5 text-slate-800">{formatFileSize(job.size)}</dd>
                </div>
                <div>
                  <dt className="text-slate-500">녹음 길이</dt>
                  <dd className="mt-0.5 text-slate-800">
                    {formatRecordingDuration(job.recording_duration_sec)}
                  </dd>
                </div>
                <div>
                  <dt className="text-slate-500">생성 시각</dt>
                  <dd className="mt-0.5 text-slate-800">
                    {formatDateTime(job.created_at)}
                  </dd>
                </div>
                <div>
                  <dt className="text-slate-500">마지막 수정</dt>
                  <dd className="mt-0.5 text-slate-800">
                    {formatDateTime(job.updated_at)}
                  </dd>
                </div>
                {job.summary_model && (
                  <div>
                    <dt className="text-slate-500">요약 모델</dt>
                    <dd className="mt-0.5 text-slate-800">{job.summary_model}</dd>
                  </div>
                )}
                {job.error_message && (
                  <div className="sm:col-span-2">
                    <dt className="text-slate-500">오류</dt>
                    <dd className="mt-0.5 text-red-700">{job.error_message}</dd>
                  </div>
                )}
              </dl>
            </section>

            <JobResultPanel job={job} onJobUpdated={setJob} />
          </>
        )}
      </div>
    </main>
  );
}
