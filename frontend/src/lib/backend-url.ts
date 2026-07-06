/** Render fromService `url`이 `https://서비스명`만 줄 때 공개 URL로 보정 */
function fixRenderPublicHost(hostname: string): string {
  if (!hostname.includes(".")) {
    return `${hostname}.onrender.com`;
  }

  return hostname;
}

/** BACKEND_URL / NEXT_PUBLIC_API_BASE_URL 정규화 */
export function normalizeBackendUrl(raw: string): string {
  const trimmed = raw.trim().replace(/\/$/, "");
  if (!trimmed) {
    return "http://127.0.0.1:8000";
  }

  if (trimmed.startsWith("http://") || trimmed.startsWith("https://")) {
    try {
      const url = new URL(trimmed);
      url.hostname = fixRenderPublicHost(url.hostname);
      return url.toString().replace(/\/$/, "");
    } catch {
      return trimmed;
    }
  }

  return `https://${fixRenderPublicHost(trimmed)}`;
}

/** 서버(Route Handler)에서 backend 주소 — Render 런타임 env 반영 */
export function getBackendUrl(): string {
  return normalizeBackendUrl(
    process.env.BACKEND_URL || "http://127.0.0.1:8000",
  );
}
