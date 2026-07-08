/** 브라우저 마이크 녹음 — HTTPS(또는 localhost)에서만 동작 */
export function canUseMicrophoneRecording(): boolean {
  if (typeof window === "undefined") {
    return true;
  }

  return window.isSecureContext;
}

export function getMicrophoneBlockedHelp(): string {
  return (
    "폰에서 녹음하려면 https:// 주소로 접속해야 합니다. " +
    "http://192.168… 또는 http://100.x…(Tailscale)로는 마이크가 차단됩니다. " +
    "MOBILE_USAGE.txt의 【방법 A】ngrok 또는 【방법 B】Dev Tunnels를 사용하세요."
  );
}

export function getSupportedRecordingMime(): string {
  if (typeof MediaRecorder === "undefined") {
    return "";
  }

  // iOS Safari는 mp4, Android Chrome은 webm 위주
  const candidates = ["audio/mp4", "audio/webm", "audio/ogg"];
  return candidates.find((mime) => MediaRecorder.isTypeSupported(mime)) || "";
}

export function recordingMimeToExtension(mime: string): string {
  if (mime.includes("mp4")) return "m4a";
  if (mime.includes("webm")) return "webm";
  if (mime.includes("ogg")) return "ogg";
  if (mime.includes("mpeg")) return "mp3";
  return "webm";
}

export function formatRecordingSeconds(total: number): string {
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  const mm = String(m).padStart(2, "0");
  const ss = String(s).padStart(2, "0");
  if (h > 0) {
    return `${h}:${mm}:${ss}`;
  }
  return `${mm}:${ss}`;
}
