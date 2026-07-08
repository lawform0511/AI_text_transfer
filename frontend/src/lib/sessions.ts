/** Phase B — 30분 구간 녹음 세션 */

export const SEGMENT_SLICE_MINUTES = 30;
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

export const END_REASON_LABELS: Record<SegmentEndReason, string> = {
  manual: "수동 종료",
  auto_30min: "30분 자동",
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
