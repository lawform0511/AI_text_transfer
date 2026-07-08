"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { fetchAdminSession, type AdminSession } from "@/lib/admin-api";
import { formatDateTimeRange } from "@/lib/format";
import { formatRecordingSeconds } from "@/lib/recording";

export default function AdminSessionPage() {
  const params = useParams();
  const sessionId = typeof params.sessionId === "string" ? params.sessionId : "";

  const [session, setSession] = useState<AdminSession | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!sessionId) return;
    void (async () => {
      try {
        setSession(await fetchAdminSession(sessionId));
      } catch (err) {
        setError(err instanceof Error ? err.message : "로드 실패");
      } finally {
        setLoading(false);
      }
    })();
  }, [sessionId]);

  const segments = [...(session?.segments ?? [])].sort((a, b) => a.seq - b.seq);

  return (
    <main className="min-h-screen bg-neutral-900 px-4 py-6 font-mono text-sm text-neutral-100">
      <div className="mx-auto max-w-5xl space-y-6">
        <header className="border border-neutral-700 p-4">
          <Link href="/admin" className="text-xs text-amber-400 underline">
            ← ADMIN
          </Link>
          {loading && <p className="mt-2 text-neutral-500">loading...</p>}
          {error && <p className="mt-2 text-red-400">{error}</p>}
          {session && (
            <>
              <h1 className="mt-2 text-lg font-bold">{session.title}</h1>
              <p className="text-xs text-neutral-400">
                {session.session_id} · {session.status} · {session.session_type}
              </p>
            </>
          )}
        </header>

        {session && (
          <section className="border border-neutral-700 p-4">
            <h2 className="mb-4 font-bold text-amber-400">타임라인 (구간 seq 순)</h2>
            <ol className="space-y-4 border-l-2 border-neutral-700 pl-4">
              {segments.map((segment) => (
                <li key={segment.segment_id} className="relative">
                  <span className="absolute -left-[1.35rem] top-1 h-3 w-3 rounded-full bg-amber-500" />
                  <div className="border border-neutral-800 bg-neutral-950 p-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-bold">#{segment.seq}</span>
                      <span className="text-neutral-400">{segment.end_reason}</span>
                      <span className="rounded bg-neutral-800 px-1.5 py-0.5 text-xs">
                        {segment.review_status}
                      </span>
                      <span className="text-neutral-500">
                        {segment.recording_duration_sec != null
                          ? formatRecordingSeconds(segment.recording_duration_sec)
                          : "-"}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-neutral-500">
                      {formatDateTimeRange(segment.started_at, segment.ended_at)}
                    </p>
                    <p className="mt-1 text-xs">
                      job: {segment.job_id} · status: {segment.job_status ?? "-"} · transcript:{" "}
                      {segment.has_transcript ? "Y" : "N"} · summary:{" "}
                      {segment.summary_type ?? "-"}
                    </p>
                    <Link
                      href={`/admin/segments/${segment.segment_id}`}
                      className="mt-2 inline-block text-amber-400 underline"
                    >
                      구간 상세 →
                    </Link>
                  </div>
                </li>
              ))}
            </ol>
            {segments.length === 0 && <p className="text-neutral-500">구간 없음</p>}
          </section>
        )}
      </div>
    </main>
  );
}
