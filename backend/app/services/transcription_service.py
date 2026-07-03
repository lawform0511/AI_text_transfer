from pathlib import Path

from app.services.audio_converter import (
    MAX_WHISPER_BYTES,
    convert_to_whisper_mp3,
    split_audio,
)
from app.services.openai_client import post_multipart

# OpenAI Whisper(whisper-1)가 지원하는 오디오 형식과 MIME 타입.
# 이 목록이 업로드 허용 형식의 단일 기준(single source of truth)이 된다.
SUPPORTED_AUDIO_FORMATS: dict[str, str] = {
    ".flac": "audio/flac",
    ".m4a": "audio/mp4",
    ".mp3": "audio/mpeg",
    ".mp4": "audio/mp4",
    ".mpeg": "audio/mpeg",
    ".mpga": "audio/mpeg",
    ".oga": "audio/ogg",
    ".ogg": "audio/ogg",
    ".wav": "audio/wav",
    ".webm": "audio/webm",
}


def is_supported_audio(extension: str) -> bool:
    return extension.lower() in SUPPORTED_AUDIO_FORMATS


def transcribe_audio_file(file_path: str) -> str:
    path = Path(file_path).resolve()

    if not path.exists():
        raise FileNotFoundError(f"Audio file not found: {path}")

    extension = path.suffix.lower()

    if extension not in SUPPORTED_AUDIO_FORMATS:
        supported = ", ".join(sorted(fmt.lstrip(".") for fmt in SUPPORTED_AUDIO_FORMATS))
        raise ValueError(
            f"지원하지 않는 오디오 형식입니다: {extension or '알 수 없음'}. "
            f"지원 형식: {supported}"
        )

    # 확장자만 m4a인 3gp/3gpp 등 컨테이너 문제를 피하기 위해
    # 항상 Whisper 친화적인 16kHz 모노 mp3로 변환한 뒤 전송한다.
    converted_path = convert_to_whisper_mp3(str(path))

    temp_files: list[Path] = [converted_path]

    try:
        # 25MB를 넘으면 여러 조각으로 나눠 각각 변환한다.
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
