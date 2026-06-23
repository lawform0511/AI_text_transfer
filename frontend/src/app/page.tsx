"use client";

import { useState } from "react";

type HealthResponse = {
  status: string;
  service: string;
};

export default function Home() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  const checkBackendHealth = async () => {
    setLoading(true);
    setErrorMessage("");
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
        setErrorMessage(error.message);
      } else {
        setErrorMessage("알 수 없는 오류가 발생했습니다.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-gray-50 px-6 py-10 text-gray-900">
      <section className="mx-auto max-w-3xl rounded-2xl bg-white p-8 shadow-sm">
        <p className="mb-3 text-sm font-semibold text-blue-600">
          AI_text_transfer
        </p>

        <h1 className="mb-4 text-3xl font-bold">
          AI 음성 텍스트 변환 및 문서 생성 서비스
        </h1>

        <p className="mb-8 text-gray-600">
          음성 파일을 업로드하면 텍스트 변환, 요약, 결정사항, 할 일,
          담당자 추출 후 DOCX/PPTX 문서로 다운로드할 수 있는 웹 서비스입니다.
        </p>

        <div className="rounded-xl border border-gray-200 p-5">
          <h2 className="mb-3 text-xl font-semibold">백엔드 연결 테스트</h2>

          <p className="mb-4 text-sm text-gray-600">
            아래 버튼을 누르면 FastAPI 백엔드의 /health API를 호출합니다.
          </p>

          <button
            onClick={checkBackendHealth}
            disabled={loading}
            className="rounded-lg bg-black px-4 py-2 text-sm font-medium text-white disabled:cursor-not-allowed disabled:bg-gray-400"
          >
            {loading ? "확인 중..." : "백엔드 상태 확인"}
          </button>

          {health && (
            <div className="mt-5 rounded-lg bg-green-50 p-4 text-sm text-green-800">
              <p className="font-semibold">백엔드 연결 성공</p>
              <p>상태: {health.status}</p>
              <p>서비스: {health.service}</p>
            </div>
          )}

          {errorMessage && (
            <div className="mt-5 rounded-lg bg-red-50 p-4 text-sm text-red-800">
              <p className="font-semibold">백엔드 연결 실패</p>
              <p>{errorMessage}</p>
            </div>
          )}
        </div>
      </section>
    </main>
  );
}