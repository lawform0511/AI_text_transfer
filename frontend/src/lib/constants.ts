import type { DownloadFormat, JobStatus, SourceType, SummaryType } from "./types";

export const SUMMARY_OPTIONS: {
  value: SummaryType;
  label: string;
  description: string;
}[] = [
  {
    value: "legal_scenario",
    label: "법률 시나리오",
    description:
      "분쟁·사건 자료를 분리해 법률 보고서 초안을 만듭니다. 법률 자문이 아닌 AI 초안입니다.",
  },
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

export const LEGAL_DISCLAIMER =
  "본 결과는 AI가 생성한 법률 시나리오 초안이며, 법률 자문·소송 전략을 대체하지 않습니다. 반드시 전문가 검토가 필요합니다.";

export const LEGAL_PREVIEW_SECTIONS = [
  { id: "legalDisclaimer", title: "면책" },
  { id: "legalWarnings", title: "정확성 검토 필요" },
  { id: "legalIntake", title: "0. 분쟁 사건 접수 카드" },
  { id: "legalHeader", title: "1. 문서 헤더" },
  { id: "legalOverview", title: "2. 사건/상담 개요" },
  { id: "legalTimeline", title: "3. 사실관계 타임라인" },
  { id: "legalFacts", title: "4. 확인된 사실 (근거)" },
  { id: "legalClaims", title: "5. 주장·입장" },
  { id: "legalDisputed", title: "6. 미확인·분쟁" },
  { id: "legalIssues", title: "7. 법적 쟁점" },
  { id: "legalScenarios", title: "8. 가능 시나리오 (추측)" },
  { id: "legalRisks", title: "9. 리스크·주의" },
  { id: "legalQuestions", title: "10. 추가 확인 질문" },
  { id: "legalDocuments", title: "11. 필요 자료" },
  { id: "legalTasks", title: "12. 후속 조치" },
  { id: "summary", title: "13. 요약" },
  { id: "dialogue", title: "화자별 대화 (AI가 추정)" },
  { id: "fullText", title: "전체 전사" },
] as const;

/** Render(Linux) 등 — HWP(한글 COM) 불가 환경. Blueprint에서 false 설정 */
const isCloudDeploy = process.env.NEXT_PUBLIC_HWP_ENABLED === "false";

export const DOWNLOAD_OPTIONS: {
  value: DownloadFormat;
  label: string;
  ready: boolean;
  note?: string;
}[] = [
  { value: "docx", label: "DOCX", ready: true },
  { value: "pptx", label: "PPTX", ready: true },
  {
    value: "hwp",
    label: "HWP",
    ready: !isCloudDeploy,
    note: isCloudDeploy ? "Linux 서버 불가" : "Windows+한글",
  },
  {
    value: "hwpx",
    label: "HWPX",
    ready: isCloudDeploy,
    note: "한글 2014+",
  },
];

export const CLOUD_DEPLOY_DOWNLOAD_HINT = isCloudDeploy
  ? "배포 서버(Linux)에서는 HWP를 지원하지 않습니다. DOCX·PPTX·HWPX를 사용하세요."
  : null;

export const DOWNLOAD_LOADING_LABELS: Partial<Record<DownloadFormat, string>> = {
  hwp: "한글에서 DOCX→HWP 변환 중입니다 (약 4~10초)...",
  hwpx: "HWPX 문서 생성 중...",
  docx: "DOCX 문서 생성 중...",
  pptx: "PPTX 문서 생성 중...",
};

export const READY_DOWNLOAD_FORMATS = new Set(
  DOWNLOAD_OPTIONS.filter((option) => option.ready).map((option) => option.value),
);

export const SOURCE_TYPE_LABELS: Record<SourceType, string> = {
  file_upload: "파일 첨부",
  browser_record: "앱 녹음",
  video_upload: "영상 업로드",
  document_upload: "문서 업로드",
  batch_upload: "혼합 업로드",
};

export const JOB_STATUS_LABELS: Record<JobStatus, string> = {
  uploaded: "업로드됨",
  transcribing: "변환 중",
  transcribed: "변환 완료",
  summarizing: "요약 중",
  completed: "완료",
  failed: "실패",
};

export const PREVIEW_SECTIONS = [
  { id: "dialogue", title: "화자별 대화 (AI가 추정)", jobKey: "dialogue" as const },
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
