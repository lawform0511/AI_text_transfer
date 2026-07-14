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

export const MAX_DOCUMENT_FILES = 10;

export type InputKind = "media" | "document";

export function getFileExtension(file: File): string {
  return `.${file.name.split(".").pop()?.toLowerCase() ?? ""}`;
}

export function isDocumentFile(file: File): boolean {
  const extension = getFileExtension(file);
  return DOCUMENT_EXTENSIONS.has(extension);
}

export function isMediaFile(file: File): boolean {
  const extension = getFileExtension(file);
  if (file.type.startsWith("audio/") || file.type.startsWith("video/")) {
    return true;
  }
  return inferSourceTypeFromFile(file) === "video_upload" || !isDocumentFile(file);
}

export function inferSourceTypeFromFile(file: File): "file_upload" | "video_upload" {
  const extension = getFileExtension(file);
  if (file.type.startsWith("video/") || VIDEO_EXTENSIONS.has(extension)) {
    return "video_upload";
  }
  return "file_upload";
}

export function classifySelectedFiles(
  files: File[],
): { kind: InputKind; files: File[] } | { kind: "mixed" } | { kind: "empty" } {
  if (files.length === 0) {
    return { kind: "empty" };
  }

  const hasDocument = files.some(isDocumentFile);
  const hasMedia = files.some((file) => !isDocumentFile(file));

  if (hasDocument && hasMedia) {
    return { kind: "mixed" };
  }

  if (hasDocument) {
    return { kind: "document", files };
  }

  return { kind: "media", files: [files[0]] };
}

export const MEDIA_UPLOAD_ACCEPT =
  ".flac,.m4a,.mp3,.mp4,.mov,.avi,.mkv,.m4v,.wmv,.mpg,.mpeg,.mpga,.oga,.ogg,.wav,.webm,audio/*,video/*";

export const DOCUMENT_UPLOAD_ACCEPT =
  ".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document";

export const UPLOAD_ACCEPT = `${MEDIA_UPLOAD_ACCEPT},${DOCUMENT_UPLOAD_ACCEPT}`;
