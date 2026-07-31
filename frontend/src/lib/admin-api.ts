import { apiUrl, parseApiError } from "@/lib/api";

export type AdminOverview = {
  sessions_total: number;
  sessions_recording: number;
  sessions_completed: number;
  segments_total: number;
  segments_pending_review: number;
  segments_in_review: number;
  review_by_status: Record<string, number>;
};

export type AdminSession = {
  session_id: string;
  title: string;
  session_type: string;
  status: string;
  segment_slice_minutes: number;
  segment_count: number;
  review_counts: Record<string, number>;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
  segments?: AdminSegment[];
};

export type AdminSegment = {
  segment_id: string;
  session_id: string;
  seq: number;
  job_id: string;
  recording_duration_sec: number | null;
  end_reason: string;
  review_status: string;
  review_status_label: string;
  started_at: string | null;
  ended_at: string;
  job_status: string | null;
  has_transcript: boolean;
  has_summary: boolean;
  summary_type: string | null;
  job?: import("./types").Job | null;
};

export type AdminSessionsResponse = {
  total: number;
  limit: number;
  offset: number;
  sessions: AdminSession[];
};

export const REVIEW_STATUS_OPTIONS = [
  { value: "pending", label: "검수 대기" },
  { value: "in_review", label: "검수 중" },
  { value: "approved", label: "승인" },
  { value: "sent", label: "발송 완료" },
] as const;

export async function fetchAdminOverview(): Promise<AdminOverview> {
  const response = await fetch(apiUrl("/api/admin/overview"));
  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "관제 개요를 불러오지 못했습니다."));
  }
  return data as AdminOverview;
}

export async function fetchAdminSessions(params?: {
  status?: string;
  session_type?: string;
  review_status?: string;
}): Promise<AdminSessionsResponse> {
  const search = new URLSearchParams();
  if (params?.status) search.set("status", params.status);
  if (params?.session_type) search.set("session_type", params.session_type);
  if (params?.review_status) search.set("review_status", params.review_status);

  const qs = search.toString();
  const response = await fetch(apiUrl(`/api/admin/sessions${qs ? `?${qs}` : ""}`));
  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "세션 목록을 불러오지 못했습니다."));
  }
  return data as AdminSessionsResponse;
}

export async function fetchAdminSession(sessionId: string): Promise<AdminSession> {
  const response = await fetch(apiUrl(`/api/admin/sessions/${sessionId}`));
  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "세션 상세를 불러오지 못했습니다."));
  }
  return data as AdminSession;
}

export async function fetchAdminSegment(segmentId: string) {
  const response = await fetch(apiUrl(`/api/admin/segments/${segmentId}`));
  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "구간 상세를 불러오지 못했습니다."));
  }
  return data as {
    segment: AdminSegment;
    session: { session_id: string; title: string; session_type: string; status: string } | null;
  };
}

export async function updateAdminReviewStatus(segmentId: string, reviewStatus: string) {
  const response = await fetch(apiUrl(`/api/admin/segments/${segmentId}/review-status`), {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ review_status: reviewStatus }),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "검수 상태 변경 실패"));
  }
  return data;
}

export function adminAudioUrl(jobId: string): string {
  return apiUrl(`/api/admin/jobs/${jobId}/audio`);
}

export async function fetchSegmentDraft(segmentId: string) {
  const response = await fetch(apiUrl(`/api/admin/segments/${segmentId}/draft`));
  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "초안을 불러오지 못했습니다."));
  }
  return data as {
    segment_id: string;
    review_status: string;
    review_notes: string | null;
    draft: Record<string, unknown>;
  };
}

export async function saveSegmentDraft(
  segmentId: string,
  draft: Record<string, unknown>,
  reviewNotes?: string,
) {
  const response = await fetch(apiUrl(`/api/admin/segments/${segmentId}/draft`), {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ draft, review_notes: reviewNotes ?? null }),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "초안 저장 실패"));
  }
  return data;
}

export async function sendSegment(segmentId: string) {
  const response = await fetch(apiUrl(`/api/admin/segments/${segmentId}/send`), {
    method: "POST",
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "발송 실패"));
  }
  return data;
}

export async function adminTranscribeJob(jobId: string) {
  const response = await fetch(apiUrl(`/api/admin/jobs/${jobId}/transcribe`), {
    method: "POST",
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "전사 실패"));
  }
  return data as { message: string; job: import("./types").Job };
}

export async function adminSummarizeJob(jobId: string, sessionType: string) {
  const response = await fetch(apiUrl(`/api/admin/jobs/${jobId}/summarize`), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_type: sessionType }),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "요약 실패"));
  }
  return data as { message: string; job: import("./types").Job };
}
