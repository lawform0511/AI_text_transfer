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

export type LegalCaseRecord = {
  case_kind: string;
  case_number: string;
  result_or_status: string;
};

/** 분쟁 사건 접수 카드 (13항목 가이드) */
export type LegalDisputeIntake = {
  matter_title: string;
  client_name_and_status: string;
  opponent_name_and_status: string;
  related_company_or_site: string;
  dispute_start_timing: string;
  dispute_core_cause: string;
  ongoing_civil_or_criminal_cases: string;
  case_numbers_and_results: LegalCaseRecord[];
  opponent_problematic_conduct: string[];
  secured_evidence: string[];
  missing_materials: string[];
  client_desired_outcome: string;
  urgent_review_items: string[];
};

export type LegalScenario = {
  disclaimer: string;
  dispute_intake?: LegalDisputeIntake;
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
  /** DOCX 4부 전문 보고서 (legal-case-report 형식) */
  case_report?: Record<string, unknown>;
};

export type DownloadFormat = "docx" | "pptx" | "hwpx" | "hwp";

export type JobStatus =
  | "uploaded"
  | "transcribing"
  | "transcribed"
  | "summarizing"
  | "completed"
  | "failed";

export type SourceType =
  | "file_upload"
  | "browser_record"
  | "video_upload"
  | "document_upload"
  | "batch_upload";

export type InputDocumentFile = {
  seq: number;
  original_filename: string;
  saved_filename: string;
  storage_path: string;
  extension: string;
  size_bytes: number;
  content_type: string | null;
  file_kind?: "document" | "audio" | "video";
};

export type InputDocumentsManifest = {
  file_count: number;
  total_size_bytes: number;
  files: InputDocumentFile[];
};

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
  input_documents?: InputDocumentsManifest | null;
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
  /** true면 백그라운드 처리 중 — 폴링 필요 */
  accepted?: boolean;
};

export type SummarizeResponse = {
  message: string;
  job: Job;
  /** true면 백그라운드 처리 중 — 폴링 필요 */
  accepted?: boolean;
};
