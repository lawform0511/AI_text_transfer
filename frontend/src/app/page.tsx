"use client";

import { use, useState } from "react";

// --- 타입 정의 ---

type HealthResponse = {
  status: string;
  service: string;
};

type SummaryType =
  | "basic"
  | "meeting"
  | "decision"
  | "presentation";

type DownloadFormat = "docx" | "pptx" | "hwpx" | "hwp";

type ProgressStep = {
  id: string;
  label: string;
};

type UploadResponse = {
  message: string;
  original_filename: string;
  saved_filename: string;
  file_extension: string;
  content_type: string | null;
  size: number;
  saved_path: string;
};

// --- 선택 옵션 목록 ---

const SUMMARY_OPTIONS: { value: SummaryType; label: string; description: string }[] = [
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

const DOWNLOAD_OPTIONS: {
  value: DownloadFormat;
  label: string;
  ready: boolean;
}[] = [
  { value: "docx", label: "DOCX", ready: true },
  { value: "pptx", label: "PPTX", ready: true },
  { value: "hwpx", label: "HWPX", ready: false },
  { value: "hwp", label: "HWP", ready: false },
];

const PROGRESS_STEPS: ProgressStep[] = [
  { id: "wait", label: "파일 대기" },
  { id: "upload", label: "업로드 준비" },
  { id: "transcribe", label: "텍스트 변환 예정" },
  { id: "summarize", label: "요약 생성 예정" },
  { id: "document", label: "문서 생성 예정" },
];

const PREVIEW_SECTIONS = [
  { id: "fullText", title: "전체 텍스트" },
  { id: "summary", title: "요약" },
  { id: "decisions", title: "결정사항" },
  { id: "tasks", title: "할 일" },
  { id: "assignees", title: "담당자" },
] as const;

// --- 메인 페이지 ---

export default function Home() {
  const [UploadResponse, setUploadResponse] = useState<File | null>(null);
  const [uploadResult, setUploadResult] = useState<UploadResponse | null>(null);
  const [uploadLoading, setUploadLoading] = useState(false);
  const [uploadError, setUploadError] = useState("");
  
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [summaryType, setSummaryType] = useState<SummaryType>("basic");
  const [downloadFormat, setDownloadFormat] = useState<DownloadFormat>("docx");

  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthLoading, setHealthLoading] = useState(false);
  const [healthError, setHealthError] = useState("");

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];

    setUploadResult(null);
    setUploadError("");

    if (!file) {
      setSelectedFile(null);
      return;
    }

    setSelectedFile(file);
  };

  const handleUpload = async () => {
    setUploadResult(null);
    setUploadError("");
  
    if (!selectedFile) {
      setUploadError("업로드할 파일을 먼저 선택해주세요.");
      return;
    }
  
    const apiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL;
  
    if (!apiBaseUrl) {
      setUploadError("NEXT_PUBLIC_API_BASE_URL 환경변수가 설정되지 않았습니다.");
      return;
    }
  
    const formData = new FormData();
    formData.append("file", selectedFile);
  
    try {
      setUploadLoading(true);
  
      const response = await fetch(`${apiBaseUrl}/api/upload`, {
        method: "POST",
        body: formData,
      });
  
      const data = await response.json();
  
      if (!response.ok) {
        throw new Error(data.detail || "파일 업로드에 실패했습니다.");
      }
  
      setUploadResult(data);
    } catch (error) {
      if (error instanceof Error) {
        setUploadError(error.message);
      } else {
        setUploadError("알 수 없는 오류가 발생했습니다.");
      }
    } finally {
      setUploadLoading(false);
    }
  };

  const clearFile = () => {
    setSelectedFile(null);
  };

  const checkBackendHealth = async () => {
    setHealthLoading(true);
    setHealthError("");
    setHealth(null);

    try {
      const apiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL;

      if (!apiBaseUrl) {
        throw new Error("NEXT_PUBLIC_API_BASE_URL 환경변수가 설정되지 않았습니다.");
      }

      const response = await fetch(`${apiBaseUrl}/health`);

      if (!response.ok) {
        throw new Error(`API 요청 실패: ${response.status}`);
      }

      const data: HealthResponse = await response.json();
      setHealth(data);
    } catch (error) {
      if (error instanceof Error) {
        setHealthError(error.message);
      } else {
        setHealthError("알 수 없는 오류가 발생했습니다.");
      }
    } finally {
      setHealthLoading(false);
    }
  };

  // 파일 선택 여부에 따라 진행 단계 표시 (아직 API 미연결)
  const activeProgressIndex = selectedFile ? 1 : 0;

  return (
    <main className="min-h-screen bg-slate-100 px-4 py-8 text-slate-900 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl space-y-6">
        {/* 상단 헤더 */}
        <header className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <p className="text-sm font-semibold text-blue-600">AI_text_transfer</p>
          <h1 className="mt-2 text-2xl font-bold sm:text-3xl">
            AI 음성 텍스트 변환 및 문서 생성
          </h1>
          <p className="mt-3 max-w-3xl text-sm text-slate-600 sm:text-base">
            음성 파일을 업로드하면 텍스트 변환, 요약, 결정사항, 할 일, 담당자 추출 후
            문서로 다운로드할 수 있습니다. (현재 Phase 2: UI만 구현, API 미연결)
          </p>
        </header>

        {/* 대시보드 본문: 설정(왼쪽) + 진행/결과(오른쪽) */}
        <div className="grid gap-6 lg:grid-cols-2">
          {/* 왼쪽: 파일 업로드 및 옵션 선택 */}
          <section className="space-y-6">
            {/* 파일 업로드 */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold">1. 음성 파일 선택</h2>
              <p className="mt-1 text-sm text-slate-500">
                mp3, wav, m4a 등 음성 파일을 선택하세요.
              </p>

              <label
                htmlFor="audio-file"
                className="mt-4 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 px-6 py-10 transition hover:border-blue-400 hover:bg-blue-50"
              >
                <span className="text-3xl">🎙️</span>
                <span className="mt-3 text-sm font-medium text-slate-700">
                  클릭하여 파일 선택
                </span>
                <span className="mt-1 text-xs text-slate-500">
                  또는 이 영역을 눌러 탐색기를 엽니다
                </span>
                {/* <input
                  id="audio-file"
                  type="file"
                  accept="audio/*"
                  className="hidden"
                  onChange={handleFileChange}
                /> */}

                <input
                  type="file"
                  accept=".mp3,.wav,.m4a,.mp4,.webm,audio/*,video/*"
                  onChange={handleFileChange}
                  className="block w-full cursor-pointer rounded-lg border border-gray-300 bg-white p-3 text-sm text-gray-700"
                />

                {selectedFile && (
                  <div className="mt-3 rounded-lg bg-gray-50 p-3 text-sm text-gray-700">
                    <p className="font-medium">선택한 파일</p>
                    <p>파일명: {selectedFile.name}</p>
                    <p>파일 크기: {(selectedFile.size / 1024 / 1024).toFixed(2)} MB</p>
                    <p>파일 형식: {selectedFile.type || "알 수 없음"}</p>
                  </div>
                )}
              </label>

              {selectedFile && (
                <div className="mt-4 flex items-start justify-between gap-3 rounded-lg bg-blue-50 p-4 text-sm">
                  <div>
                    <p className="font-medium text-blue-900">{selectedFile.name}</p>
                    <p className="mt-1 text-blue-700">
                      {(selectedFile.size / 1024 / 1024).toFixed(2)} MB
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={clearFile}
                    className="shrink-0 rounded-md border border-blue-200 px-2 py-1 text-xs text-blue-700 hover:bg-blue-100"
                  >
                    제거
                  </button>
                </div>
              )}
            </div>

            {/* 요약 방식 선택 */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold">2. 요약 방식 선택</h2>
              <div className="mt-4 space-y-2">
                {SUMMARY_OPTIONS.map((option) => (
                  <label
                    key={option.value}
                    className={`flex cursor-pointer items-start gap-3 rounded-xl border p-4 transition ${
                      summaryType === option.value
                        ? "border-blue-500 bg-blue-50"
                        : "border-slate-200 hover:border-slate-300"
                    }`}
                  >
                    <input
                      type="radio"
                      name="summary-type"
                      value={option.value}
                      checked={summaryType === option.value}
                      onChange={() => setSummaryType(option.value)}
                      className="mt-1"
                    />
                    <span>
                      <span className="block font-medium">{option.label}</span>
                      <span className="mt-0.5 block text-sm text-slate-500">
                        {option.description}
                      </span>
                    </span>
                  </label>
                ))}
              </div>
            </div>

            {/* 다운로드 형식 선택 */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold">3. 다운로드 형식 선택</h2>
              <div className="mt-4 grid grid-cols-2 gap-3">
                {DOWNLOAD_OPTIONS.map((option) => (
                  <label
                    key={option.value}
                    className={`relative flex cursor-pointer flex-col items-center rounded-xl border p-4 text-center transition ${
                      !option.ready
                        ? "cursor-not-allowed border-slate-200 bg-slate-50 opacity-70"
                        : downloadFormat === option.value
                          ? "border-blue-500 bg-blue-50"
                          : "border-slate-200 hover:border-slate-300"
                    }`}
                  >
                    <input
                      type="radio"
                      name="download-format"
                      value={option.value}
                      checked={downloadFormat === option.value}
                      disabled={!option.ready}
                      onChange={() => setDownloadFormat(option.value)}
                      className="sr-only"
                    />
                    <span className="font-semibold">{option.label}</span>
                    {!option.ready && (
                      <span className="mt-1 rounded-full bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-800">
                        준비중
                      </span>
                    )}
                  </label>
                ))}
              </div>
            </div>

            {/* 변환 시작 버튼 (API 미연결 상태) */}
            <button
              type="button"
              onClick={handleUpload}
              disabled={uploadLoading || !selectedFile}
              className="mt-6 w-full rounded-lg bg-black px-4 py-3 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:bg-gray-400"
            >
              {uploadLoading ? "업로드 중..." : "변환 시작"}
            </button>

            {uploadError && (
              <div className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-700">
                {uploadError}
              </div>
            )}
            {uploadResult && (
              <div className="mt-3 rounded-lg bg-green-50 p-3 text-sm text-green-700">
                {uploadResult.message}
              </div>
            )}
          </section>

          {/* 오른쪽: 진행 상태 + 결과 미리보기 */}
          <section className="space-y-6">
            {/* 변환 진행 상태 */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold">변환 진행 상태</h2>
              <ol className="mt-5 space-y-3">
                {PROGRESS_STEPS.map((step, index) => {
                  const isDone = index < activeProgressIndex;
                  const isCurrent = index === activeProgressIndex;

                  return (
                    <li
                      key={step.id}
                      className={`flex items-center gap-3 rounded-lg border px-4 py-3 text-sm ${
                        isCurrent
                          ? "border-blue-300 bg-blue-50 font-medium text-blue-900"
                          : isDone
                            ? "border-green-200 bg-green-50 text-green-800"
                            : "border-slate-200 bg-slate-50 text-slate-500"
                      }`}
                    >
                      <span
                        className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
                          isCurrent
                            ? "bg-blue-600 text-white"
                            : isDone
                              ? "bg-green-600 text-white"
                              : "bg-slate-300 text-slate-600"
                        }`}
                      >
                        {isDone ? "✓" : index + 1}
                      </span>
                      <span>{step.label}</span>
                      {isCurrent && (
                        <span className="ml-auto text-xs text-blue-600">진행 중</span>
                      )}
                    </li>
                  );
                })}
              </ol>
            </div>

            {/* 결과 미리보기 */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <h2 className="text-lg font-semibold">결과 미리보기</h2>
              <p className="mt-1 text-sm text-slate-500">
                변환이 완료되면 아래 영역에 결과가 표시됩니다.
              </p>

              <div className="mt-4 space-y-4">
                {PREVIEW_SECTIONS.map((section) => (
                  <div
                    key={section.id}
                    className="rounded-xl border border-slate-200 bg-slate-50 p-4"
                  >
                    <h3 className="text-sm font-semibold text-slate-800">
                      {section.title}
                    </h3>
                    <p className="mt-2 text-sm text-slate-400">
                      아직 결과가 없습니다.
                    </p>
                  </div>
                ))}
              </div>

              <button
                type="button"
                disabled
                className="mt-5 w-full rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-400"
              >
                문서 다운로드 (준비중)
              </button>
            </div>
          </section>
        </div>

        {/* 개발자 확인 영역: 백엔드 health check */}
        <footer className="rounded-xl border border-dashed border-slate-300 bg-white p-4 text-xs text-slate-500">
          <div className="flex flex-wrap items-center gap-3">
            <span className="font-medium text-slate-600">개발자 확인</span>
            <button
              type="button"
              onClick={checkBackendHealth}
              disabled={healthLoading}
              className="rounded-md border border-slate-300 px-2 py-1 text-xs hover:bg-slate-50 disabled:opacity-50"
            >
              {healthLoading ? "확인 중..." : "/health 테스트"}
            </button>
            {health && (
              <span className="text-green-700">
                OK — {health.status} / {health.service}
              </span>
            )}
            {healthError && (
              <span className="text-red-600">오류 — {healthError}</span>
            )}
          </div>
        </footer>
      </div>
    </main>
  );
}
