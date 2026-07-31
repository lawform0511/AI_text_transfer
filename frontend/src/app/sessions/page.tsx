"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { fetchSessions } from "@/lib/session-api";
import { formatDateTimeShort } from "@/lib/format";
import {
  formatSliceDurationLabel,
  SEGMENT_SLICE_MINUTES,
  SESSION_STATUS_LABELS,
  SESSION_TYPE_LABELS,
  type MeetingSession,
} from "@/lib/sessions";

export default function SessionsPage() {
  const [sessions, setSessions] = useState<MeetingSession[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    void (async () => {
      try {
        const data = await fetchSessions();
        setSessions(data.sessions);
      } catch (err) {
        setError(err instanceof Error ? err.message : "목록을 불러오지 못했습니다.");
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  return (
    <main className="min-h-screen bg-slate-100 px-4 py-8 text-slate-900 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-4xl space-y-6">
        <header className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold">녹음 세션</h1>
              <p className="mt-2 text-sm text-slate-600">
                {formatSliceDurationLabel(SEGMENT_SLICE_MINUTES)} 단위로 녹음·업로드합니다.
                {/* 각 구간은 별도 Job으로 변환할 수 있습니다. */}
              </p>
            </div>
            <Link
              href="/sessions/record"
              className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-blue-700"
            >
              새 세션 녹음
            </Link>
          </div>
          {/* <p className="mt-3 text-xs text-slate-500">
            상세 설명: <code className="rounded bg-slate-100 px-1">docs/reports/phase-b.md</code>
          </p> */}
        </header>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          {loading && <p className="text-sm text-slate-400">불러오는 중...</p>}
          {error && (
            <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</div>
          )}
          {!loading && !error && sessions.length === 0 && (
            <p className="text-sm text-slate-400">아직 세션이 없습니다.</p>
          )}
          <ul className="space-y-3">
            {sessions.map((session) => (
              <li key={session.session_id}>
                <Link
                  href={`/sessions/${session.session_id}`}
                  className="block rounded-xl border border-slate-200 bg-slate-50 p-4 transition hover:border-slate-300 hover:bg-white"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="font-semibold text-slate-900">{session.title}</p>
                    <span className="rounded-full bg-slate-200 px-2 py-0.5 text-xs font-medium text-slate-700">
                      {SESSION_STATUS_LABELS[session.status]}
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    {SESSION_TYPE_LABELS[session.session_type]} · 구간 {session.segment_count}개 ·{" "}
                    {formatDateTimeShort(session.created_at)}
                  </p>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </main>
  );
}
