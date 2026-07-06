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

export function inferSourceTypeFromFile(file: File): "file_upload" | "video_upload" {
  const extension = `.${file.name.split(".").pop()?.toLowerCase() ?? ""}`;
  if (file.type.startsWith("video/") || VIDEO_EXTENSIONS.has(extension)) {
    return "video_upload";
  }
  return "file_upload";
}

export const UPLOAD_ACCEPT =
  ".flac,.m4a,.mp3,.mp4,.mov,.avi,.mkv,.m4v,.wmv,.mpg,.mpeg,.mpga,.oga,.ogg,.wav,.webm,audio/*,video/*";
