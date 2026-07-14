"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import DeckViewer from "@/views/presentation-template/DeckViewer";
import { apiUrl, parseApiError } from "@/lib/api";
import { mapJobToPresentationDeck } from "@/lib/presentation-template/map-job-to-deck";
import type { Job } from "@/lib/types";

export default function JobPresentationPage() {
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
      setJob(null);
      setError(err instanceof Error ? err.message : "작업 정보를 불러오지 못했습니다.");
    } finally {
      setLoading(false);
    }
  }, [jobId]);

  useEffect(() => {
    void fetchJob();
  }, [fetchJob]);

  if (loading) {
    return (
      <main className="flex min-h-[50vh] items-center justify-center text-slate-600">
        PPT 미리보기 불러오는 중...
      </main>
    );
  }

  if (error || !job) {
    return (
      <main className="mx-auto max-w-3xl px-4 py-12">
        <p className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error || "작업을 찾을 수 없습니다."}
        </p>
        <Link href={`/jobs/${jobId}`} className="mt-4 inline-block text-sm text-blue-600">
          ← 작업 상세로
        </Link>
      </main>
    );
  }

  if (job.status !== "completed" || !job.summary) {
    return (
      <main className="mx-auto max-w-3xl px-4 py-12">
        <p className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          요약이 완료된 작업만 PPT 미리보기를 사용할 수 있습니다.
        </p>
        <Link href={`/jobs/${jobId}`} className="mt-4 inline-block text-sm text-blue-600">
          ← 작업 상세로
        </Link>
      </main>
    );
  }

  const deck = mapJobToPresentationDeck(job);

  return (
    <>
      <div className="border-b border-slate-200 bg-white px-4 py-3">
        <Link
          href={`/jobs/${jobId}`}
          className="text-sm font-medium text-blue-600 hover:text-blue-700"
        >
          ← {job.original_filename}
        </Link>
      </div>
      <DeckViewer
        deck={deck}
        title={job.original_filename ?? "PPT 미리보기"}
        subtitle="Job 데이터 연동 · 웹 미리보기와 PPTX 다운로드 동일 구조"
        downloadUrl={apiUrl(`/api/jobs/${jobId}/download?format=pptx`)}
      />
    </>
  );
}
