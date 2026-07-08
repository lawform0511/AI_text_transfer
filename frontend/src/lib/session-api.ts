import { apiUrl, parseApiError } from "@/lib/api";
import { SEGMENT_SLICE_MINUTES } from "@/lib/sessions";
import type {
  MeetingSession,
  MeetingSessionType,
  SegmentEndReason,
  SessionsListResponse,
} from "@/lib/sessions";

export async function createSession(
  title: string,
  sessionType: MeetingSessionType,
): Promise<MeetingSession> {
  const response = await fetch(apiUrl("/api/sessions"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      title,
      session_type: sessionType,
      segment_slice_minutes: SEGMENT_SLICE_MINUTES,
    }),
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "세션 시작에 실패했습니다."));
  }

  return data.session as MeetingSession;
}

export async function fetchSession(sessionId: string): Promise<MeetingSession> {
  const response = await fetch(apiUrl(`/api/sessions/${sessionId}`));
  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "세션 정보를 불러오지 못했습니다."));
  }
  return data as MeetingSession;
}

export async function fetchSessions(): Promise<SessionsListResponse> {
  const response = await fetch(apiUrl("/api/sessions?limit=20"));
  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "세션 목록을 불러오지 못했습니다."));
  }
  return data as SessionsListResponse;
}

export async function uploadSessionSegment(
  sessionId: string,
  file: File,
  options: {
    recordingDurationSec: number;
    endReason: SegmentEndReason;
    segmentStartedAt?: string;
  },
): Promise<{ segment: unknown; job: unknown; seq: number }> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("recording_duration_sec", String(options.recordingDurationSec));
  formData.append("end_reason", options.endReason);
  if (options.segmentStartedAt) {
    formData.append("segment_started_at", options.segmentStartedAt);
  }

  const response = await fetch(apiUrl(`/api/sessions/${sessionId}/segments`), {
    method: "POST",
    body: formData,
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "구간 업로드에 실패했습니다."));
  }

  return data as { segment: unknown; job: unknown; seq: number };
}

export async function completeSession(sessionId: string): Promise<MeetingSession> {
  const response = await fetch(apiUrl(`/api/sessions/${sessionId}/complete`), {
    method: "POST",
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(parseApiError(data, "세션 종료에 실패했습니다."));
  }
  return data.session as MeetingSession;
}
