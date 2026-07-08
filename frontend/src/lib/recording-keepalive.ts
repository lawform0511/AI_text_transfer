/** 모바일 녹음 유지 — 화면 꺼짐 방지(Wake Lock) + 백그라운드 오디오 세션 유지 */

export const RECORDING_CHUNK_MS = 5000;

type WakeLockSentinel = {
  release: () => Promise<void>;
};

export function createRecordingKeepAlive() {
  let wakeLock: WakeLockSentinel | null = null;
  let audioCleanup: (() => void) | null = null;

  async function requestWakeLock(): Promise<void> {
    if (typeof navigator === "undefined" || !("wakeLock" in navigator)) {
      return;
    }

    try {
      if (wakeLock) {
        await wakeLock.release().catch(() => {});
        wakeLock = null;
      }
      wakeLock = await navigator.wakeLock.request("screen");
    } catch {
      // 권한 거부·미지원 — 녹음 자체는 계속
    }
  }

  async function releaseWakeLock(): Promise<void> {
    if (!wakeLock) {
      return;
    }
    await wakeLock.release().catch(() => {});
    wakeLock = null;
  }

  function attachStreamKeepAlive(stream: MediaStream): void {
    detachStreamKeepAlive();

    const AudioCtx =
      window.AudioContext ??
      (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!AudioCtx) {
      return;
    }

    const ctx = new AudioCtx();
    const source = ctx.createMediaStreamSource(stream);
    const gain = ctx.createGain();
    // 완전 0이면 iOS가 세션을 끊을 수 있어 극소 볼륨 유지
    gain.gain.value = 0.0001;
    source.connect(gain);
    gain.connect(ctx.destination);
    void ctx.resume();

    audioCleanup = () => {
      source.disconnect();
      gain.disconnect();
      void ctx.close().catch(() => {});
      audioCleanup = null;
    };
  }

  function detachStreamKeepAlive(): void {
    audioCleanup?.();
    audioCleanup = null;
  }

  async function activate(stream: MediaStream): Promise<void> {
    await requestWakeLock();
    attachStreamKeepAlive(stream);
  }

  async function deactivate(): Promise<void> {
    detachStreamKeepAlive();
    await releaseWakeLock();
  }

  /** 탭·앱 복귀 시 Wake Lock·오디오 세션 재요청 */
  async function onPageVisible(stream: MediaStream | null): Promise<void> {
    await requestWakeLock();
    if (stream?.active) {
      attachStreamKeepAlive(stream);
    }
  }

  return {
    activate,
    deactivate,
    onPageVisible,
  };
}

export function isRecorderActive(
  recorder: MediaRecorder | null,
  stream: MediaStream | null,
): boolean {
  if (!recorder || !stream) {
    return false;
  }
  if (recorder.state !== "recording") {
    return false;
  }
  const track = stream.getAudioTracks()[0];
  return Boolean(track?.readyState === "live" && track.enabled);
}
