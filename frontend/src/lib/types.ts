export type SummaryType =
  | "basic"
  | "meeting"
  | "decision"
  | "presentation"
  | "legal_scenario";

export type LegalConfidence = "high" | "medium" | "low";

export type LegalParticipant = {
  role: string;
  name_or_description: string;
};

export type LegalConfirmedFact = {
  statement: string;
  evidence_quote: string;
};

export type LegalScenarioItem = {
  id: string;
  title: string;
  premise: string;
  possible_outcome: string;
  risks: string;
  evidence_basis: string;
  legal_considerations?: string;
  procedural_next_steps?: string;
  confidence: LegalConfidence;
};

export type LegalTimelineItem = {
  sequence: string;
  date_or_period: string;
  description: string;
  evidence_quote: string;
  certainty: "confirmed" | "alleged" | "inferred";
};

export type LegalClaimItem = {
  party: string;
  position: string;
  evidence_quote: string;
  note: string;
};

export type LegalDisputedItem = {
  statement: string;
  reason: string;
};

export type LegalScenario = {
  disclaimer: string;
  document_header?: {
    matter_title: string;
    consultation_type: string;
    recorded_at_hint: string;
  };
  overview: {
    topic: string;
    participants: LegalParticipant[];
    consultation_context: string;
  };
  factual_timeline?: LegalTimelineItem[];
  confirmed_facts: LegalConfirmedFact[];
  claims_and_positions?: LegalClaimItem[];
  disputed_or_unverified?: LegalDisputedItem[];
  legal_issues: string[];
  scenarios: LegalScenarioItem[];
  risks_and_cautions: string[];
  questions_to_confirm: string[];
  required_documents?: string[];
  follow_up_tasks: string[];
  accuracy_warnings: string[];
};

export type DownloadFormat = "docx" | "pptx" | "hwpx" | "hwp";

export type JobStatus =
  | "uploaded"
  | "transcribing"
  | "transcribed"
  | "summarizing"
  | "generating_documents"
  | "completed"
  | "failed";

export type SourceType = "file_upload" | "browser_record" | "video_upload";

export type Job = {
  job_id: string;
  source_type: SourceType;
  status: JobStatus;
  original_filename: string;
  saved_filename: string;
  saved_path: string;
  file_extension: string;
  content_type: string | null;
  size: number;
  extracted_audio_path: string | null;
  recording_duration_sec: number | null;
  created_at: string;
  updated_at: string;
  error_message: string | null;
  transcript: string | null;
  transcript_path: string | null;
  transcript_completed_at: string | null;
  dialogue: string | null;
  dialogue_path: string | null;
  summary_type: SummaryType | null;
  summary: string | null;
  decisions: string[];
  tasks: string[];
  assignees: string[];
  legal_scenario: LegalScenario | null;
  summary_path: string | null;
  summary_completed_at: string | null;
  summary_model: string | null;
  /** Phase D — 세션 구간 Job 검수·발송 */
  segment_id?: string | null;
  segment_review_status?: string | null;
  delivery_status?: string | null;
  delivery_blocked?: boolean;
  is_delivered?: boolean;
  delivered_at?: string | null;
};

export type JobListItem = {
  job_id: string;
  source_type: SourceType;
  status: JobStatus;
  original_filename: string;
  summary_type: SummaryType | null;
  recording_duration_sec: number | null;
  created_at: string;
  updated_at: string;
};

export type JobsListResponse = {
  total: number;
  limit: number;
  offset: number;
  jobs: JobListItem[];
};

export type ProcessingStep = "idle" | "uploading" | "transcribing" | "summarizing";

export type HealthResponse = {
  status: string;
  service: string;
};

export type UploadResponse = {
  message: string;
  job: Job;
};

export type TranscribeResponse = {
  message: string;
  job: Job;
};

export type SummarizeResponse = {
  message: string;
  job: Job;
};
