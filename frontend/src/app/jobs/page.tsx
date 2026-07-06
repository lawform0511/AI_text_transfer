"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import JobsTable from "@/components/JobsTable";
import { SOURCE_TYPE_LABELS } from "@/lib/constants";
import { apiUrl, parseApiError } from "@/lib/api";
import type { JobsListResponse, SourceType } from "@/lib/types";

const PAGE_SIZE = 20;

type SourceFilter = "all" | SourceType;

export default function JobsPage() {
  const router = useRouter();
  const [jobs, setJobs] = useState<JobsListResponse["jobs"]>([]);
  const [total, setTotal] = useState(0);
  const [offset, setOffset] = useState(0);
  const [sourceFilter, setSourceFilter] = useState<SourceFilter>("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchJobs = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const params = new URLSearchParams({
        limit: String(PAGE_SIZE),
        offset: String(offset),
      });

      if (sourceFilter !== "all") {
        params.set("source_type", sourceFilter);
      }

      const response = await fetch(apiUrl(`/api/jobs?${params.toString()}`), {
        signal: AbortSignal.timeout(10_000),
      });
      const data: JobsListResponse = await response.json();

      if (!response.ok) {
        throw new Error(parseApiError(data, "작업 목록을 불러오지 못했습니다."));
      }

      setJobs(data.jobs);
      setTotal(data.total);
    } catch (err) {
      if (err instanceof Error) {
        if (err.name === "TimeoutError" || err.message.includes("timed out")) {
          setError(
            "작업 목록 요청 시간이 초과되었습니다. 백엔드가 실행 중인지, jobs.db가 손상되지 않았는지 확인하세요.",
          );
        } else {
          setError(err.message);
        }
      } else {
        setError("작업 목록을 불러오지 못했습니다.");
      }
    } finally {
      setLoading(false);
    }
  }, [offset, sourceFilter]);

  useEffect(() => {
    void fetchJobs();
  }, [fetchJobs]);

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const currentPage = Math.floor(offset / PAGE_SIZE) + 1;

  return (
    <main className="min-h-screen bg-slate-100 px-4 py-8 text-slate-900 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl space-y-6">
        <header className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold">작업 이력</h1>
              <p className="mt-2 mb-4 text-sm text-slate-600">
                저장된 변환 작업 목록입니다. 행을 클릭하면 상세 결과를
                확인할 수 있습니다.
              </p>
              <Link
              href="/"
              className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-blue-700"
              >
                새 변환 시작
              </Link>
            </div>
          </div>
        </header>

        <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-2">
              {(
                [
                  { value: "all", label: "전체" },
                  { value: "file_upload", label: SOURCE_TYPE_LABELS.file_upload },
                  { value: "video_upload", label: SOURCE_TYPE_LABELS.video_upload },
                  { value: "browser_record", label: SOURCE_TYPE_LABELS.browser_record },
                ] as const
              ).map((option) => (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => {
                    setSourceFilter(option.value);
                    setOffset(0);
                  }}
                  className={`rounded-full px-3 py-1 text-sm font-medium transition ${
                    sourceFilter === option.value
                      ? "bg-blue-600 text-white"
                      : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                  }`}
                >
                  {option.label}
                </button>
              ))}
            </div>

            <button
              type="button"
              onClick={() => void fetchJobs()}
              disabled={loading}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-600 transition hover:bg-slate-50 disabled:opacity-50"
            >
              {loading ? "불러오는 중..." : "새로고침"}
            </button>
          </div>

          {error && (
            <div className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
              {error}
            </div>
          )}

          <div className="mt-4">
            {loading && jobs.length === 0 ? (
              <p className="text-sm text-slate-400">작업 목록을 불러오는 중...</p>
            ) : jobs.length === 0 ? (
              <p className="text-sm text-slate-400">저장된 작업이 없습니다.</p>
            ) : (
              <JobsTable
                jobs={jobs}
                onRowClick={(jobId) => router.push(`/jobs/${jobId}`)}
              />
            )}
          </div>

          {total > PAGE_SIZE && (
            <div className="mt-6 flex flex-wrap items-center justify-between gap-3 text-sm text-slate-600">
              <span>
                총 {total}건 · {currentPage} / {totalPages} 페이지
              </span>
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={offset === 0 || loading}
                  onClick={() => setOffset((prev) => Math.max(0, prev - PAGE_SIZE))}
                  className="rounded-md border border-slate-300 px-3 py-1.5 disabled:opacity-50"
                >
                  이전
                </button>
                <button
                  type="button"
                  disabled={offset + PAGE_SIZE >= total || loading}
                  onClick={() => setOffset((prev) => prev + PAGE_SIZE)}
                  className="rounded-md border border-slate-300 px-3 py-1.5 disabled:opacity-50"
                >
                  다음
                </button>
              </div>
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
