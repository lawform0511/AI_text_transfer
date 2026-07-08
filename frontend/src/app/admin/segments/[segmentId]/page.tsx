"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import {
  adminAudioUrl,
  fetchAdminSegment,
  fetchSegmentDraft,
  REVIEW_STATUS_OPTIONS,
  saveSegmentDraft,
  sendSegment,
  updateAdminReviewStatus,
  type AdminSegment,
} from "@/lib/admin-api";

export default function AdminSegmentPage() {
  const params = useParams();
  const segmentId = typeof params.segmentId === "string" ? params.segmentId : "";

  const [segment, setSegment] = useState<AdminSegment | null>(null);
  const [sessionTitle, setSessionTitle] = useState("");
  const [sessionId, setSessionId] = useState("");
  const [reviewStatus, setReviewStatus] = useState("pending");
  const [summaryText, setSummaryText] = useState("");
  const [legalJson, setLegalJson] = useState("");
  const [reviewNotes, setReviewNotes] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const job = segment?.job ?? null;
  const isSent = reviewStatus === "sent";

  const loadAll = async () => {
    const data = await fetchAdminSegment(segmentId);
    setSegment(data.segment);
    setReviewStatus(data.segment.review_status);
    setSessionTitle(data.session?.title ?? "");
    setSessionId(data.session?.session_id ?? data.segment.session_id);

    const draftData = await fetchSegmentDraft(segmentId);
    setReviewNotes(draftData.review_notes ?? "");
    const draft = draftData.draft;
    setSummaryText(String(draft.summary ?? ""));
    setLegalJson(
      draft.legal_scenario ? JSON.stringify(draft.legal_scenario, null, 2) : "",
    );
  };

  useEffect(() => {
    if (!segmentId) return;
    void (async () => {
      try {
        await loadAll();
      } catch (err) {
        setError(err instanceof Error ? err.message : "로드 실패");
      } finally {
        setLoading(false);
      }
    })();
  }, [segmentId]);

  const saveReviewStatus = async () => {
    setError("");
    setMessage("");
    try {
      await updateAdminReviewStatus(segmentId, reviewStatus);
      setMessage("검수 상태 저장됨");
    } catch (err) {
      setError(err instanceof Error ? err.message : "저장 실패");
    }
  };

  const saveDraft = async () => {
    setError("");
    setMessage("");
    try {
      let legalScenario: unknown = null;
      if (legalJson.trim()) {
        legalScenario = JSON.parse(legalJson) as unknown;
      }
      await saveSegmentDraft(
        segmentId,
        {
          summary_type: job?.summary_type ?? "legal_scenario",
          summary: summaryText,
          decisions: job?.decisions ?? [],
          tasks: job?.tasks ?? [],
          assignees: job?.assignees ?? [],
          legal_scenario: legalScenario,
        },
        reviewNotes,
      );
      setMessage("검수 초안 저장됨");
    } catch (err) {
      setError(err instanceof Error ? err.message : "초안 저장 실패");
    }
  };

  const handleSend = async () => {
    setError("");
    setMessage("");
    try {
      await sendSegment(segmentId);
      setReviewStatus("sent");
      setMessage("사용자에게 발송됨 (/results 에서 확인)");
    } catch (err) {
      setError(err instanceof Error ? err.message : "발송 실패");
    }
  };

  return (
    <main className="min-h-screen bg-neutral-900 px-4 py-6 font-mono text-sm text-neutral-100">
      <div className="mx-auto max-w-5xl space-y-4">
        <header className="border border-neutral-700 p-4">
          <Link href="/admin" className="text-xs text-amber-400 underline">
            ← ADMIN
          </Link>
          {sessionId && (
            <Link
              href={`/admin/sessions/${sessionId}`}
              className="ml-3 text-xs text-amber-400 underline"
            >
              세션: {sessionTitle || sessionId}
            </Link>
          )}
          {loading && <p className="mt-2 text-neutral-500">loading...</p>}
          {segment && (
            <h1 className="mt-2 text-lg font-bold">
              구간 #{segment.seq} — {segment.segment_id}
            </h1>
          )}
        </header>

        {error && <div className="border border-red-800 p-3 text-red-300">{error}</div>}
        {message && <div className="border border-green-800 p-3 text-green-300">{message}</div>}

        {segment && (
          <>
            <section className="border border-neutral-700 p-4">
              <h2 className="mb-2 font-bold text-amber-400">검수 워크플로 (Phase D)</h2>
              <p className="mb-2 text-xs text-neutral-500">
                pending → in_review → approved → [발송] → sent
              </p>
              <div className="flex flex-wrap gap-2">
                <select
                  value={reviewStatus}
                  onChange={(e) => setReviewStatus(e.target.value)}
                  disabled={isSent}
                  className="border border-neutral-600 bg-neutral-800 px-2 py-1 disabled:opacity-50"
                >
                  {REVIEW_STATUS_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  disabled={isSent}
                  onClick={() => void saveReviewStatus()}
                  className="border border-amber-600 px-3 py-1 text-amber-400 disabled:opacity-50"
                >
                  상태 저장
                </button>
                <button
                  type="button"
                  disabled={isSent || reviewStatus !== "approved"}
                  onClick={() => void handleSend()}
                  className="border border-emerald-600 px-3 py-1 text-emerald-400 disabled:opacity-50"
                >
                  사용자 발송
                </button>
              </div>
              <p className="mt-2 text-xs text-neutral-500">
                job: {segment.job_id} · {segment.job_status}
              </p>
            </section>

            <section className="border border-neutral-700 p-4">
              <h2 className="mb-2 font-bold text-amber-400">편집기 (검수 초안)</h2>
              <label className="block text-xs text-neutral-400">
                요약 (executive_summary)
                <textarea
                  value={summaryText}
                  disabled={isSent}
                  onChange={(e) => setSummaryText(e.target.value)}
                  rows={4}
                  className="mt-1 w-full border border-neutral-700 bg-black p-2 text-xs text-neutral-100"
                />
              </label>
              <label className="mt-3 block text-xs text-neutral-400">
                legal_scenario JSON
                <textarea
                  value={legalJson}
                  disabled={isSent}
                  onChange={(e) => setLegalJson(e.target.value)}
                  rows={12}
                  className="mt-1 w-full border border-neutral-700 bg-black p-2 text-xs text-neutral-100"
                />
              </label>
              <label className="mt-3 block text-xs text-neutral-400">
                검수 메모
                <textarea
                  value={reviewNotes}
                  disabled={isSent}
                  onChange={(e) => setReviewNotes(e.target.value)}
                  rows={2}
                  className="mt-1 w-full border border-neutral-700 bg-black p-2 text-xs text-neutral-100"
                />
              </label>
              <button
                type="button"
                disabled={isSent}
                onClick={() => void saveDraft()}
                className="mt-3 border border-amber-600 px-3 py-1 text-amber-400 disabled:opacity-50"
              >
                초안 저장
              </button>
            </section>

            <section className="border border-neutral-700 p-4">
              <h2 className="mb-2 font-bold text-amber-400">오디오</h2>
              {job?.job_id ? (
                <audio controls className="w-full max-w-md" src={adminAudioUrl(job.job_id)}>
                  <track kind="captions" />
                </audio>
              ) : (
                <p className="text-neutral-500">오디오 없음</p>
              )}
            </section>

            <section className="border border-neutral-700 p-4">
              <h2 className="mb-2 font-bold text-amber-400">전사</h2>
              <pre className="max-h-64 overflow-auto whitespace-pre-wrap border border-neutral-800 bg-black p-3 text-xs">
                {job?.transcript ?? "(전사 없음)"}
              </pre>
            </section>
          </>
        )}
      </div>
    </main>
  );
}
