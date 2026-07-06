import type { DownloadFormat, JobStatus, SourceType, SummaryType } from "./types";

export const SUMMARY_OPTIONS: {
  value: SummaryType;
  label: string;
  description: string;
}[] = [
  {
    value: "basic",
    label: "기본 요약",
    description: "핵심 내용을 짧게 정리합니다.",
  },
  {
    value: "meeting",
    label: "회의록 형식",
    description: "참석자, 안건, 논의 내용 형태로 정리합니다.",
  },
  {
    value: "decision",
    label: "결정사항/할일 중심",
    description: "결정된 내용과 후속 할 일을 중심으로 정리합니다.",
  },
  {
    value: "presentation",
    label: "발표자료 형식",
    description: "슬라이드에 적합한 구조로 정리합니다.",
  },
];

export const DOWNLOAD_OPTIONS: {
  value: DownloadFormat;
  label: string;
  ready: boolean;
  note?: string;
}[] = [
  { value: "docx", label: "DOCX", ready: true },
  { value: "pptx", label: "PPTX", ready: true },
  { value: "hwp", label: "HWP", ready: true },
  { value: "hwpx", label: "HWPX", ready: false, note: "한글 2014+" },
];

export const READY_DOWNLOAD_FORMATS = new Set(
  DOWNLOAD_OPTIONS.filter((option) => option.ready).map((option) => option.value),
);

export const SOURCE_TYPE_LABELS: Record<SourceType, string> = {
  file_upload: "파일 첨부",
  browser_record: "앱 녹음",
  video_upload: "영상 업로드",
};

export const JOB_STATUS_LABELS: Record<JobStatus, string> = {
  uploaded: "업로드됨",
  transcribing: "변환 중",
  transcribed: "변환 완료",
  summarizing: "요약 중",
  generating_documents: "문서 생성 중",
  completed: "완료",
  failed: "실패",
};

export const PREVIEW_SECTIONS = [
  { id: "dialogue", title: "화자별 대화 (AI 추정)", jobKey: "dialogue" as const },
  { id: "fullText", title: "전체 텍스트", jobKey: "transcript" as const },
  { id: "summary", title: "요약", jobKey: null },
  { id: "decisions", title: "결정사항", jobKey: null },
  { id: "tasks", title: "할 일", jobKey: null },
  { id: "assignees", title: "담당자", jobKey: null },
] as const;

export const PROGRESS_STEPS = [
  { id: "wait", label: "파일 대기" },
  { id: "upload", label: "업로드" },
  { id: "transcribe", label: "텍스트 변환" },
  { id: "summarize", label: "요약 생성" },
  { id: "document", label: "문서 생성" },
] as const;
