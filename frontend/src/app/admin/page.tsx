"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import {
  fetchAdminOverview,
  fetchAdminSessions,
  type AdminOverview,
  type AdminSession,
} from "@/lib/admin-api";
import { formatDateTimeShort } from "@/lib/format";

export default function AdminPage() {
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [sessions, setSessions] = useState<AdminSession[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [reviewFilter, setReviewFilter] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    void (async () => {
      try {
        const [ov, list] = await Promise.all([
          fetchAdminOverview(),
          fetchAdminSessions(),
        ]);
        setOverview(ov);
        setSessions(list.sessions);
      } catch (err) {
        setError(err instanceof Error ? err.message : "로드 실패");
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const reload = async () => {
    setLoading(true);
    setError("");
    try {
      const list = await fetchAdminSessions({
        status: statusFilter || undefined,
        review_status: reviewFilter || undefined,
      });
      setSessions(list.sessions);
    } catch (err) {
      setError(err instanceof Error ? err.message : "로드 실패");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-neutral-900 px-4 py-6 font-mono text-sm text-neutral-100">
      <div className="mx-auto max-w-6xl space-y-6">
        <header className="border border-neutral-700 p-4">
          <h1 className="text-lg font-bold text-amber-400">관제</h1>
          <p className="mt-1 text-xs text-neutral-400">
            Phase C — 세션·구간 검수용 (인증 없음, 운영 전 Phase E에서 보호 필요)
          </p>
          <p className="mt-2 text-xs text-neutral-500">
            보고서: <code>docs/reports/phase-c.md</code>
          </p>
        </header>

        {error && <div className="border border-red-700 bg-red-950 p-3 text-red-300">{error}</div>}

        {overview && (
          <section className="grid grid-cols-2 gap-2 border border-neutral-700 p-4 md:grid-cols-4">
            <Stat label="세션" value={overview.sessions_total} />
            <Stat label="녹음 중" value={overview.sessions_recording} />
            <Stat label="구간 합계" value={overview.segments_total} />
            <Stat label="검수 대기" value={overview.segments_pending_review} />
          </section>
        )}

        <section className="border border-neutral-700 p-4">
          <div className="mb-3 flex flex-wrap gap-2">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="border border-neutral-600 bg-neutral-800 px-2 py-1"
            >
              <option value="">세션 상태 전체</option>
              <option value="recording">recording</option>
              <option value="completed">completed</option>
            </select>
            <select
              value={reviewFilter}
              onChange={(e) => setReviewFilter(e.target.value)}
              className="border border-neutral-600 bg-neutral-800 px-2 py-1"
            >
              <option value="">검수 상태 전체</option>
              <option value="pending">pending</option>
              <option value="in_review">in_review</option>
              <option value="approved">approved</option>
              <option value="sent">sent</option>
            </select>
            <button
              type="button"
              onClick={() => void reload()}
              className="border border-amber-600 px-3 py-1 text-amber-400 hover:bg-amber-950"
            >
              필터 적용
            </button>
          </div>

          {loading && <p className="text-neutral-500">loading...</p>}

          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-neutral-700 text-neutral-400">
                <th className="p-2">제목</th>
                <th className="p-2">상태</th>
                <th className="p-2">유형</th>
                <th className="p-2">구간</th>
                <th className="p-2">검수(pending/in_review/...)</th>
                <th className="p-2">생성</th>
              </tr>
            </thead>
            <tbody>
              {sessions.map((session) => (
                <tr key={session.session_id} className="border-b border-neutral-800 hover:bg-neutral-800">
                  <td className="p-2">
                    <Link
                      href={`/admin/sessions/${session.session_id}`}
                      className="text-amber-400 underline"
                    >
                      {session.title}
                    </Link>
                  </td>
                  <td className="p-2">{session.status}</td>
                  <td className="p-2">{session.session_type}</td>
                  <td className="p-2">{session.segment_count}</td>
                  <td className="p-2">
                    {Object.entries(session.review_counts)
                      .filter(([, count]) => count > 0)
                      .map(([k, v]) => `${k}:${v}`)
                      .join(" ")}
                  </td>
                  <td className="p-2">{formatDateTimeShort(session.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!loading && sessions.length === 0 && (
            <p className="mt-4 text-neutral-500">세션 없음</p>
          )}
        </section>
      </div>
    </main>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="border border-neutral-800 p-2">
      <p className="text-neutral-500">{label}</p>
      <p className="text-xl text-white">{value}</p>
    </div>
  );
}
