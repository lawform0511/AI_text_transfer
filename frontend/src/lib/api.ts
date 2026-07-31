/** 터널(HTTPS) 주소 — LTE/외부 접속 시 같은 출처로 API 프록시 */
import { normalizeBackendUrl } from "./backend-url";

const TUNNEL_HOST_SUFFIXES = [
  ".ngrok-free.app",
  ".ngrok-free.dev",
  ".ngrok.io",
  ".trycloudflare.com",
  ".devtunnels.ms",
  ".loca.lt",
  ".ts.net",
];

function isTunnelHostname(hostname: string): boolean {
  return TUNNEL_HOST_SUFFIXES.some((suffix) => hostname.endsWith(suffix));
}

/**
 * API 베이스 URL.
 * - "" (빈 문자열): Next.js Route Handler → 같은 도메인 /api (LTE·터널·Render 프록시)
 * - https://backend...: Render 등에서 백엔드 직접 호출
 */
export function getApiBaseUrl(): string {
  const explicit = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  if (explicit) {
    return normalizeBackendUrl(explicit);
  }

  if (process.env.NEXT_PUBLIC_USE_API_PROXY === "true") {
    return "";
  }

  if (typeof window !== "undefined") {
    const { hostname } = window.location;

    if (isTunnelHostname(hostname)) {
      return "";
    }

    if (hostname !== "localhost" && hostname !== "127.0.0.1") {
      return `http://${hostname}:8000`;
    }
  }

  return "http://localhost:8000";
}

/** Render·터널 — Route Handler로 같은 출처 /api 호출 */
export function usesSameOriginApiProxy(): boolean {
  return getApiBaseUrl() === "";
}

/** 연결 오류 메시지용 */
export function describeApiTarget(): string {
  if (usesSameOriginApiProxy()) {
    return "API 프록시 (Render BACKEND_URL)";
  }

  return getApiBaseUrl();
}

/**
 * Next.js 프록시를 거치지 않는 백엔드 URL.
 * 대용량·다중 파일 업로드, OCR·전사처럼 긴 요청에 사용.
 */
export function getDirectApiBaseUrl(): string {
  const explicit = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  if (explicit) {
    return normalizeBackendUrl(explicit);
  }

  if (typeof window !== "undefined") {
    const { hostname } = window.location;
    if (hostname !== "localhost" && hostname !== "127.0.0.1") {
      return `http://${hostname}:8000`;
    }
  }

  return "http://127.0.0.1:8000";
}

/** 장시간·대용량 API — 백엔드 직접 호출 */
export function apiDirectUrl(path: string): string {
  const base = getDirectApiBaseUrl();
  const normalized = path.startsWith("/") ? path : `/${path}`;
  return `${base}${normalized}`;
}

/**
 * Render Free 슬립 깨우기. /health 를 여러 번 시도한다.
 * 첫 요청은 30~90초 걸릴 수 있다.
 */
export async function wakeBackend(options?: {
  attempts?: number;
  timeoutMs?: number;
}): Promise<void> {
  const attempts = options?.attempts ?? 4;
  const timeoutMs = options?.timeoutMs ?? 90_000;
  let lastError: unknown;

  for (let i = 0; i < attempts; i += 1) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);
    try {
      const response = await fetch(apiDirectUrl("/health"), {
        method: "GET",
        cache: "no-store",
        signal: controller.signal,
      });
      if (response.ok) {
        return;
      }
      lastError = new Error(`health ${response.status}`);
    } catch (error) {
      lastError = error;
    } finally {
      clearTimeout(timer);
    }
  }

  const detail =
    lastError instanceof Error ? lastError.message : "unknown";
  throw new TypeError(
    `백엔드(${describeApiTarget()})가 아직 응답하지 않습니다. ` +
      `Render Free는 잠든 뒤 깨는 데 1분 걸릴 수 있습니다. ` +
      `잠시 후 다시 시도하세요. (${detail})`,
  );
}


/** API 경로. base가 ""이면 `/api/...` (프록시 모드) */
export function apiUrl(path: string): string {
  const base = getApiBaseUrl();
  const normalized = path.startsWith("/") ? path : `/${path}`;
  return base ? `${base}${normalized}` : normalized;
}

export function parseApiError(data: unknown, fallback: string): string {
  if (
    typeof data === "object" &&
    data !== null &&
    "detail" in data &&
    typeof (data as { detail: unknown }).detail === "string"
  ) {
    return (data as { detail: string }).detail;
  }

  return fallback;
}

/** JSON이 아닌 500(예: Internal Server Error) 응답도 안전하게 처리 */
export async function readJsonResponse<T>(
  response: Response,
  fallbackMessage: string,
): Promise<{ ok: boolean; data: T; errorMessage: string | null }> {
  const raw = await response.text();

  if (!raw.trim()) {
    if (!response.ok) {
      return {
        ok: false,
        data: {} as T,
        errorMessage: `${fallbackMessage} (HTTP ${response.status})`,
      };
    }
    return { ok: true, data: {} as T, errorMessage: null };
  }

  try {
    const data = JSON.parse(raw) as T;
    if (!response.ok) {
      return {
        ok: false,
        data,
        errorMessage: parseApiError(data, fallbackMessage),
      };
    }
    return { ok: true, data, errorMessage: null };
  } catch {
    const snippet = raw.replace(/\s+/g, " ").trim().slice(0, 200);
    const detail = snippet || fallbackMessage;
    return {
      ok: false,
      data: {} as T,
      errorMessage: response.ok
        ? `서버 응답을 해석하지 못했습니다: ${detail}`
        : `${fallbackMessage}: ${detail} (HTTP ${response.status})`,
    };
  }
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => {
    window.setTimeout(resolve, ms);
  });
}

/** Job 상태가 목표에 도달할 때까지 폴링 (문서 OCR·음성 전사 등 장시간 작업) */
export async function pollJobUntil<TJob extends { status: string; error_message?: string | null }>(
  jobId: string,
  options: {
    targetStatuses: string[];
    intervalMs?: number;
    timeoutMs?: number;
    onProgress?: (job: TJob) => void;
    failureMessage?: string;
    timeoutMessage?: string;
  },
): Promise<TJob> {
  const {
    targetStatuses,
    intervalMs = 2500,
    timeoutMs = 20 * 60 * 1000,
    onProgress,
    failureMessage = "작업 처리에 실패했습니다.",
    timeoutMessage = "작업 처리 시간이 초과되었습니다. 잠시 후 다시 시도하세요.",
  } = options;

  const started = Date.now();

  while (Date.now() - started < timeoutMs) {
    const response = await fetch(apiDirectUrl(`/api/jobs/${jobId}`));
    const result = await readJsonResponse<TJob>(
      response,
      "작업 상태를 확인하지 못했습니다.",
    );

    if (!result.ok) {
      throw new Error(result.errorMessage ?? "작업 상태를 확인하지 못했습니다.");
    }

    const currentJob = result.data;
    onProgress?.(currentJob);

    if (currentJob.status === "failed") {
      throw new Error(currentJob.error_message ?? failureMessage);
    }

    if (targetStatuses.includes(currentJob.status)) {
      return currentJob;
    }

    await sleep(intervalMs);
  }

  throw new Error(timeoutMessage);
}
