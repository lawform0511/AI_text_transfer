export type SummaryType =
  | "basic"
  | "meeting"
  | "decision"
  | "presentation";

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
  summary_path: string | null;
  summary_completed_at: string | null;
  summary_model: string | null;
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
