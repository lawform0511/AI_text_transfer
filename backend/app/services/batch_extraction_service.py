"""문서·음성·영상 혼합 묶음 텍스트 추출."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import uuid4

from app.services.audio_converter import extract_audio_to_storage
from app.services.batch_upload_config import (
    FILE_KIND_AUDIO,
    FILE_KIND_DOCUMENT,
    FILE_KIND_VIDEO,
)
from app.services.document_extraction_service import extract_document_text
from app.services.transcription_service import transcribe_audio_file

_KIND_LABELS = {
    FILE_KIND_DOCUMENT: "문서",
    FILE_KIND_AUDIO: "음성",
    FILE_KIND_VIDEO: "영상",
}


def _transcribe_media_file(*, storage_path: str, file_kind: str) -> str:
    path = Path(storage_path)
    if not path.exists():
        raise FileNotFoundError(f"파일을 찾을 수 없습니다: {storage_path}")

    if file_kind == FILE_KIND_AUDIO:
        return transcribe_audio_file(str(path))

    if file_kind == FILE_KIND_VIDEO:
        extracted = extract_audio_to_storage(str(path), uuid4().hex)
        return transcribe_audio_file(str(extracted))

    raise ValueError(f"전사할 수 없는 미디어 종류입니다: {file_kind}")


def extract_batch_bundle(files: list[dict[str, Any]]) -> str:
    if not files:
        raise ValueError("추출할 파일이 없습니다.")

    total = len(files)
    sections: list[str] = []

    for index, file_entry in enumerate(files, start=1):
        original_filename = str(file_entry.get("original_filename", "파일")).strip()
        storage_path = str(file_entry.get("storage_path", "")).strip()
        extension = str(file_entry.get("extension", "")).strip()
        file_kind = str(file_entry.get("file_kind") or FILE_KIND_DOCUMENT).strip()

        if not storage_path:
            raise ValueError(f"파일 경로가 없습니다: {original_filename}")

        label = _KIND_LABELS.get(file_kind, "파일")
        header = f"===== {label} {index}/{total}: {original_filename} ====="

        if file_kind == FILE_KIND_DOCUMENT:
            body = extract_document_text(storage_path, extension)
        else:
            body = _transcribe_media_file(storage_path=storage_path, file_kind=file_kind)

        sections.append(f"{header}\n{body}")

    combined = "\n\n".join(sections).strip()
    if not combined:
        raise ValueError("추출·변환된 텍스트가 없습니다.")

    return combined
