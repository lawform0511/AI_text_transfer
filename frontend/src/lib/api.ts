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
 * - "" (빈 문자열): Next.js rewrites → 같은 도메인 /api, /health (LTE·터널 권장)
 * - http://host:8000: 사내망 IP 직접 접속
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
