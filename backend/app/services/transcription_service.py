from pathlib import Path

from app.services.audio_converter import (
    MAX_WHISPER_BYTES,
    convert_to_whisper_mp3,
    split_audio,
)
from app.services.openai_client import post_multipart

# 순수 오디오 업로드
SUPPORTED_AUDIO_ONLY_FORMATS: dict[str, str] = {
    ".flac": "audio/flac",
    ".m4a": "audio/mp4",
    ".mp3": "audio/mpeg",
    ".mpeg": "audio/mpeg",
    ".mpga": "audio/mpeg",
    ".oga": "audio/ogg",
    ".ogg": "audio/ogg",
    ".wav": "audio/wav",
}

# 영상 업로드 (음성 트랙 추출 후 전사)
SUPPORTED_VIDEO_FORMATS: dict[str, str] = {
    ".mp4": "video/mp4",
    ".mov": "video/quicktime",
    ".avi": "video/x-msvideo",
    ".mkv": "video/x-matroska",
    ".webm": "video/webm",
    ".m4v": "video/x-m4v",
    ".wmv": "video/x-ms-wmv",
    ".mpg": "video/mpeg",
}

# upload / transcribe 공통 허용 목록
SUPPORTED_UPLOAD_FORMATS: dict[str, str] = {
    **SUPPORTED_AUDIO_ONLY_FORMATS,
    **SUPPORTED_VIDEO_FORMATS,
}

# 하위 호환 alias
SUPPORTED_AUDIO_FORMATS = SUPPORTED_UPLOAD_FORMATS


def is_supported_upload(extension: str) -> bool:
    return extension.lower() in SUPPORTED_UPLOAD_FORMATS


def is_supported_audio(extension: str) -> bool:
    return is_supported_upload(extension)


def transcribe_audio_file(file_path: str) -> str:
    path = Path(file_path).resolve()

    if not path.exists():
        raise FileNotFoundError(f"Audio file not found: {path}")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_UPLOAD_FORMATS:
        supported = ", ".join(sorted(fmt.lstrip(".") for fmt in SUPPORTED_UPLOAD_FORMATS))
        raise ValueError(
            f"지원하지 않는 파일 형식입니다: {extension or '알 수 없음'}. "
            f"지원 형식: {supported}"
        )

    converted_path = convert_to_whisper_mp3(str(path))

    temp_files: list[Path] = [converted_path]

    try:
        if converted_path.stat().st_size <= MAX_WHISPER_BYTES:
            chunks = [converted_path]
        else:
            chunks = split_audio(str(converted_path))
            temp_files.extend(chunks)

        texts = [_request_transcription(chunk) for chunk in chunks]
    finally:
        for temp_file in temp_files:
            temp_file.unlink(missing_ok=True)

    text = " ".join(part.strip() for part in texts if part.strip())

    if not text.strip():
        raise RuntimeError("Transcription returned empty text.")

    return text


def _request_transcription(audio_path: Path) -> str:
    payload = post_multipart(
        "/audio/transcriptions",
        fields={
            "model": "whisper-1",
            "response_format": "json",
            "language": "ko",
        },
        files={
            "file": ("audio.mp3", audio_path.read_bytes(), "audio/mpeg"),
        },
    )

    text = payload.get("text", "")

    if not isinstance(text, str):
        return ""

    return text
