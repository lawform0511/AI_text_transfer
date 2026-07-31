export function formatDuration(totalSeconds: number): string {
  const minutes = Math.floor(totalSeconds / 60)
    .toString()
    .padStart(2, "0");
  const seconds = (totalSeconds % 60).toString().padStart(2, "0");
  return `${minutes}:${seconds}`;
}

export function formatRecordingDuration(sec: number | null): string {
  if (sec == null) {
    return "-";
  }
  return formatDuration(sec);
}

const DISPLAY_TZ = "Asia/Seoul";

/** DB·API ISO 문자열 → Date (타임존 없으면 UTC로 간주) */
export function parseStoredDateTime(value: string): Date {
  const raw = value.trim();
  if (!raw) {
    return new Date(NaN);
  }

  if (/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}/.test(raw)) {
    return parseStoredDateTime(raw.replace(" ", "T"));
  }

  if (/[zZ]$/.test(raw) || /[+-]\d{2}:?\d{2}$/.test(raw)) {
    return new Date(raw);
  }

  const normalized = raw.includes("T") ? raw : `${raw}T00:00:00`;
  const withoutMs = normalized.replace(/\.\d+(?=[+-Z]|$)/, "");
  return new Date(`${withoutMs}Z`);
}

/** 연·초 없이 MM-DD HH:mm (한국 시간) */
export function formatDateTimeShort(iso: string | null | undefined): string {
  if (!iso) {
    return "-";
  }

  const date = parseStoredDateTime(iso);
  if (Number.isNaN(date.getTime())) {
    return iso;
  }

  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: DISPLAY_TZ,
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(date);

  const pick = (type: Intl.DateTimeFormatPartTypes) =>
    parts.find((part) => part.type === type)?.value ?? "";

  return `${pick("month")}-${pick("day")} ${pick("hour")}:${pick("minute")}`;
}

/** 상세 화면도 동일 형식 */
export function formatDateTime(iso: string | null | undefined): string {
  return formatDateTimeShort(iso);
}

export function formatDateTimeRange(
  start: string | null | undefined,
  end: string | null | undefined,
): string {
  if (!start && !end) {
    return "-";
  }
  if (!start) {
    return formatDateTimeShort(end);
  }
  if (!end) {
    return formatDateTimeShort(start);
  }
  return `${formatDateTimeShort(start)} → ${formatDateTimeShort(end)}`;
}

export function stripFileExtension(filename: string): string {
  const trimmed = filename.trim();
  const lastDot = trimmed.lastIndexOf(".");
  if (lastDot <= 0) {
    return trimmed;
  }
  return trimmed.slice(0, lastDot);
}

export function formatFileSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
