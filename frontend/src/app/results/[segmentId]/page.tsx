"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import JobResultPanel from "@/components/JobResultPanel";
import { fetchDelivery } from "@/lib/deliveries-api";
import { formatDateTimeShort } from "@/lib/format";
import type { Job } from "@/lib/types";

export default function ResultDetailPage() {
  const params = useParams();
  const segmentId = typeof params.segmentId === "string" ? params.segmentId : "";

  const [job, setJob] = useState<Job | null>(null);
  const [meta, setMeta] = useState<{ session_title: string; seq: number; sent_at: string | null } | null>(
    null,
  );
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!segmentId) return;
    void (async () => {
      try {
        const data = await fetchDelivery(segmentId);
        setJob(data.job as Job);
        setMeta({
          session_title: data.session_title,
          seq: data.seq,
          sent_at: data.sent_at,
        });
      } catch (err) {
        setError(err instanceof Error ? err.message : "불러오기 실패");
      } finally {
        setLoading(false);
      }
    })();
  }, [segmentId]);

  return (
    <main className="min-h-screen bg-slate-100 px-4 py-8 text-slate-900 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-4xl space-y-6">
        <header className="rounded-2xl border border-emerald-200 bg-emerald-50 p-6 shadow-sm">
          <Link href="/results" className="text-sm font-medium text-emerald-700 underline">
            ← 받은 결과 목록
          </Link>
          {loading && <p className="mt-2 text-sm text-slate-500">불러오는 중...</p>}
          {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
          {meta && (
            <>
              <h1 className="mt-2 text-xl font-bold">
                {meta.session_title} · 구간 #{meta.seq}
              </h1>
              <p className="mt-1 text-sm text-emerald-800">
                검수·발송 완료 — {formatDateTimeShort(meta.sent_at)}
              </p>
            </>
          )}
        </header>

        {job && (
          <JobResultPanel
            job={job}
            onJobUpdated={(updated) => setJob(updated)}
          />
        )}
      </div>
    </main>
  );
}
