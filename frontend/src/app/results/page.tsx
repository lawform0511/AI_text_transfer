"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { fetchDeliveries, type DeliveryListItem } from "@/lib/deliveries-api";
import { formatDateTimeShort } from "@/lib/format";

export default function ResultsPage() {
  const [deliveries, setDeliveries] = useState<DeliveryListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    void (async () => {
      try {
        const data = await fetchDeliveries();
        setDeliveries(data.deliveries);
      } catch (err) {
        setError(err instanceof Error ? err.message : "불러오기 실패");
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  return (
    <main className="min-h-screen bg-slate-100 px-4 py-8 text-slate-900 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-3xl space-y-6">
        <header className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h1 className="text-2xl font-bold">받은 상담·회의 결과</h1>
          <p className="mt-2 text-sm text-slate-600">
            관제에서 검수·승인 후 발송된 구간 결과만 표시됩니다.
          </p>
        </header>

        <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          {loading && <p className="text-sm text-slate-400">불러오는 중...</p>}
          {error && <p className="text-sm text-red-600">{error}</p>}
          {!loading && !error && deliveries.length === 0 && (
            <p className="text-sm text-slate-400">아직 발송된 결과가 없습니다.</p>
          )}
          <ul className="space-y-3">
            {deliveries.map((item) => (
              <li key={item.segment_id}>
                <Link
                  href={`/results/${item.segment_id}`}
                  className="block rounded-xl border border-slate-200 bg-slate-50 p-4 hover:bg-white"
                >
                  <p className="font-semibold">
                    {item.session_title || "세션"} · 구간 #{item.seq}
                  </p>
                  <p className="mt-1 line-clamp-2 text-sm text-slate-600">
                    {item.summary_preview || "(요약 없음)"}
                  </p>
                  <p className="mt-2 text-xs text-slate-400">
                    발송 {formatDateTimeShort(item.sent_at)}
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
