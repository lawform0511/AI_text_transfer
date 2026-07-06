/** 서버(Route Handler)에서 backend 주소 — Render 런타임 env 반영 */
export function getBackendUrl(): string {
  const raw = (process.env.BACKEND_URL || "http://127.0.0.1:8000").trim();

  if (!raw) {
    return "http://127.0.0.1:8000";
  }

  const withoutTrailingSlash = raw.replace(/\/$/, "");

  if (
    withoutTrailingSlash.startsWith("http://") ||
    withoutTrailingSlash.startsWith("https://")
  ) {
    return withoutTrailingSlash;
  }

  return `https://${withoutTrailingSlash}`;
}
