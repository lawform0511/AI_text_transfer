"""다중·혼합 업로드 제한 (프론트 media.ts와 동기화)."""

from pathlib import Path

from app.services.document_extraction_service import SUPPORTED_DOCUMENT_FORMATS
from app.services.transcription_service import (
    SUPPORTED_AUDIO_ONLY_FORMATS,
    SUPPORTED_VIDEO_FORMATS,
)

MAX_BATCH_FILES = 10
MAX_AUDIO_FILES = 3
MAX_VIDEO_FILES = 2

FILE_KIND_DOCUMENT = "document"
FILE_KIND_AUDIO = "audio"
FILE_KIND_VIDEO = "video"


def classify_upload_file_kind(*, original_filename: str, file_extension: str) -> str:
    extension = file_extension.lower()
    if extension in SUPPORTED_DOCUMENT_FORMATS:
        return FILE_KIND_DOCUMENT
    if extension in SUPPORTED_VIDEO_FORMATS:
        return FILE_KIND_VIDEO
    if extension in SUPPORTED_AUDIO_ONLY_FORMATS:
        return FILE_KIND_AUDIO

    name = Path(original_filename).suffix.lower()
    if name in SUPPORTED_DOCUMENT_FORMATS:
        return FILE_KIND_DOCUMENT
    if name in SUPPORTED_VIDEO_FORMATS:
        return FILE_KIND_VIDEO
    if name in SUPPORTED_AUDIO_ONLY_FORMATS:
        return FILE_KIND_AUDIO

    supported = ", ".join(
        sorted(
            fmt.lstrip(".")
            for fmt in (
                set(SUPPORTED_DOCUMENT_FORMATS)
                | set(SUPPORTED_AUDIO_ONLY_FORMATS)
                | set(SUPPORTED_VIDEO_FORMATS)
            )
        )
    )
    raise ValueError(
        f"지원하지 않는 파일 형식입니다: {extension or name or '알 수 없음'}. "
        f"지원 형식: {supported}"
    )


def validate_batch_file_kinds(file_kinds: list[str]) -> None:
    if not file_kinds:
        raise ValueError("업로드할 파일을 선택해주세요.")
    if len(file_kinds) > MAX_BATCH_FILES:
        raise ValueError(f"파일은 최대 {MAX_BATCH_FILES}개까지 선택할 수 있습니다.")

    audio_count = sum(1 for kind in file_kinds if kind == FILE_KIND_AUDIO)
    video_count = sum(1 for kind in file_kinds if kind == FILE_KIND_VIDEO)

    if audio_count > MAX_AUDIO_FILES:
        raise ValueError(f"음성 파일은 최대 {MAX_AUDIO_FILES}개까지 선택할 수 있습니다.")
    if video_count > MAX_VIDEO_FILES:
        raise ValueError(f"영상 파일은 최대 {MAX_VIDEO_FILES}개까지 선택할 수 있습니다.")
