/** Phase B — 구간 녹음 세션 (길이: .env.local) */

function parseSliceMinutes(): number {
  const raw = process.env.NEXT_PUBLIC_SEGMENT_SLICE_MINUTES?.trim();
  if (!raw) {
    return 30;
  }
  const value = Number.parseInt(raw, 10);
  if (Number.isNaN(value) || value < 1 || value > 180) {
    return 30;
  }
  return value;
}

/** 구간 길이(분). 테스트 시 frontend/.env.local 과 backend/.env 값을 같게 맞출 것 */
export const SEGMENT_SLICE_MINUTES = parseSliceMinutes();
export const SEGMENT_SLICE_SECONDS = SEGMENT_SLICE_MINUTES * 60;

export type MeetingSessionStatus = "recording" | "completed";
export type MeetingSessionType = "general_meeting" | "legal_meeting";
export type SegmentEndReason = "manual" | "auto_30min" | "session_end";

export type MeetingSegment = {
  segment_id: string;
  session_id: string;
  seq: number;
  slice_index: number;
  job_id: string;
  recording_duration_sec: number | null;
  end_reason: SegmentEndReason;
  review_status: string;
  started_at: string | null;
  ended_at: string;
  created_at: string;
  job?: import("./types").Job | null;
};

export type MeetingSession = {
  session_id: string;
  title: string;
  session_type: MeetingSessionType;
  status: MeetingSessionStatus;
  segment_slice_minutes: number;
  segment_count: number;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
  segments?: MeetingSegment[];
};

export type SessionsListResponse = {
  total: number;
  limit: number;
  offset: number;
  sessions: MeetingSession[];
};

export function segmentEndReasonLabel(
  reason: SegmentEndReason,
  sliceMinutes: number = SEGMENT_SLICE_MINUTES,
): string {
  if (reason === "auto_30min") {
    return `${sliceMinutes}분 자동`;
  }
  return END_REASON_LABELS[reason];
}

export const END_REASON_LABELS: Record<
  Exclude<SegmentEndReason, "auto_30min">,
  string
> = {
  manual: "수동 종료",
  session_end: "세션 종료",
};

export const SESSION_TYPE_LABELS: Record<MeetingSessionType, string> = {
  general_meeting: "일반 회의",
  legal_meeting: "법률 상담·미팅",
};

export const SESSION_STATUS_LABELS: Record<MeetingSessionStatus, string> = {
  recording: "녹음 중",
  completed: "종료",
};

export function formatSliceDurationLabel(minutes: number = SEGMENT_SLICE_MINUTES): string {
  return `${minutes}분`;
}
