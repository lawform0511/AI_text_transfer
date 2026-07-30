/** 영상 업로드 확장자 (백엔드 SUPPORTED_VIDEO_FORMATS와 동기화) */
export const VIDEO_EXTENSIONS = new Set([
  ".mp4",
  ".mov",
  ".avi",
  ".mkv",
  ".webm",
  ".m4v",
  ".wmv",
  ".mpg",
]);

/** 문서 업로드 확장자 (백엔드 SUPPORTED_DOCUMENT_FORMATS와 동기화) */
export const DOCUMENT_EXTENSIONS = new Set([".pdf", ".docx"]);

/** 음성 전용 확장자 (백엔드 SUPPORTED_AUDIO_ONLY_FORMATS와 동기화) */
export const AUDIO_EXTENSIONS = new Set([
  ".flac",
  ".m4a",
  ".mp3",
  ".mpeg",
  ".mpga",
  ".oga",
  ".ogg",
  ".wav",
]);

export const MAX_BATCH_FILES = 10;
export const MAX_AUDIO_FILES = 3;
export const MAX_VIDEO_FILES = 2;

/** @deprecated MAX_BATCH_FILES 사용 */
export const MAX_DOCUMENT_FILES = MAX_BATCH_FILES;

export type FileKind = "document" | "audio" | "video";
export type InputKind = "media" | "document" | "batch";

export function getFileExtension(file: File): string {
  return `.${file.name.split(".").pop()?.toLowerCase() ?? ""}`;
}

export function getFileKind(file: File): FileKind {
  const extension = getFileExtension(file);

  if (DOCUMENT_EXTENSIONS.has(extension)) {
    return "document";
  }

  if (file.type.startsWith("video/") || VIDEO_EXTENSIONS.has(extension)) {
    return "video";
  }

  if (file.type.startsWith("audio/") || AUDIO_EXTENSIONS.has(extension)) {
    return "audio";
  }

  return "audio";
}

export function isDocumentFile(file: File): boolean {
  return getFileKind(file) === "document";
}

export function isVideoFile(file: File): boolean {
  return getFileKind(file) === "video";
}

export function inferSourceTypeFromFile(file: File): "file_upload" | "video_upload" {
  return isVideoFile(file) ? "video_upload" : "file_upload";
}

export type ClassifiedFiles =
  | { kind: "empty" }
  | { kind: "invalid"; message: string }
  | { kind: "media"; files: File[] }
  | { kind: "document"; files: File[] }
  | { kind: "batch"; files: File[] };

function countFileKinds(files: File[]) {
  let documents = 0;
  let audio = 0;
  let video = 0;

  for (const file of files) {
    const kind = getFileKind(file);
    if (kind === "document") {
      documents += 1;
    } else if (kind === "video") {
      video += 1;
    } else {
      audio += 1;
    }
  }

  return { documents, audio, video };
}

export function validateSelectedFiles(files: File[]): string | null {
  if (files.length === 0) {
    return null;
  }

  if (files.length > MAX_BATCH_FILES) {
    return `파일은 최대 ${MAX_BATCH_FILES}개까지 선택할 수 있습니다.`;
  }

  const { audio, video } = countFileKinds(files);

  if (audio > MAX_AUDIO_FILES) {
    return `음성 파일은 최대 ${MAX_AUDIO_FILES}개까지 선택할 수 있습니다.`;
  }

  if (video > MAX_VIDEO_FILES) {
    return `영상 파일은 최대 ${MAX_VIDEO_FILES}개까지 선택할 수 있습니다.`;
  }

  return null;
}

export function classifySelectedFiles(files: File[]): ClassifiedFiles {
  if (files.length === 0) {
    return { kind: "empty" };
  }

  const validationError = validateSelectedFiles(files);
  if (validationError) {
    return { kind: "invalid", message: validationError };
  }

  const { documents, audio, video } = countFileKinds(files);
  const mediaCount = audio + video;

  if (documents > 0 && mediaCount > 0) {
    return { kind: "batch", files };
  }

  if (documents > 0) {
    return { kind: "document", files };
  }

  if (mediaCount > 1) {
    return { kind: "batch", files };
  }

  return { kind: "media", files };
}

export function describeSelectedFiles(files: File[]): string {
  const { documents, audio, video } = countFileKinds(files);
  const parts: string[] = [];

  if (documents > 0) {
    parts.push(`문서 ${documents}개`);
  }
  if (audio > 0) {
    parts.push(`음성 ${audio}개`);
  }
  if (video > 0) {
    parts.push(`영상 ${video}개`);
  }

  return parts.join(" · ") || "선택된 파일";
}

export const MEDIA_UPLOAD_ACCEPT =
  ".flac,.m4a,.mp3,.mp4,.mov,.avi,.mkv,.m4v,.wmv,.mpg,.mpeg,.mpga,.oga,.ogg,.wav,.webm,audio/*,video/*";

export const DOCUMENT_UPLOAD_ACCEPT =
  ".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document";

export const UPLOAD_ACCEPT = `${MEDIA_UPLOAD_ACCEPT},${DOCUMENT_UPLOAD_ACCEPT}`;
