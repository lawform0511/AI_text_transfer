import subprocess
from pathlib import Path

import imageio_ffmpeg

# OpenAI Whisper의 파일당 25MB 제한. 여유를 두고 24MB를 기준으로 삼는다.
MAX_WHISPER_BYTES = 24 * 1024 * 1024
# 조각당 길이(초). 16kHz 모노 64kbps 기준 10분 ≒ 약 4.8MB로 제한 안에 넉넉히 들어간다.
SEGMENT_SECONDS = 600

BASE_DIR = Path(__file__).resolve().parents[2]
EXTRACTED_AUDIO_DIR = BASE_DIR / "storage" / "audio"


def get_ffmpeg_path() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def _encode_to_whisper_mp3(source: Path, output_path: Path) -> None:
    """소스(오디오/영상)를 Whisper 친화적인 16kHz 모노 mp3로 변환한다."""
    if not source.exists():
        raise FileNotFoundError(f"Source file not found: {source}")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    command = [
        get_ffmpeg_path(),
        "-y",
        "-i",
        str(source),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-b:a",
        "64k",
        "-f",
        "mp3",
        str(output_path),
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    if result.returncode != 0 or not output_path.exists():
        detail = (result.stderr or "").strip().splitlines()[-1:] or ["unknown error"]
        raise RuntimeError(f"오디오 변환에 실패했습니다: {detail[0]}")


def convert_to_whisper_mp3(source_path: str) -> Path:
    """임시 mp3로 변환. 호출 측에서 사용 후 삭제."""
    import tempfile

    source = Path(source_path).resolve()
    tmp_dir = Path(tempfile.gettempdir())
    output_path = tmp_dir / f"{source.stem}_whisper.mp3"
    _encode_to_whisper_mp3(source, output_path)
    return output_path


def extract_audio_to_storage(source_path: str, job_id: str) -> Path:
    """영상에서 음성을 추출해 storage/audio/{job_id}.mp3에 저장한다 (B: 캐시)."""
    source = Path(source_path).resolve()
    output_path = EXTRACTED_AUDIO_DIR / f"{job_id}.mp3"
    _encode_to_whisper_mp3(source, output_path)
    return output_path


def split_audio(mp3_path: str, segment_seconds: int = SEGMENT_SECONDS) -> list[Path]:
    """mp3를 지정한 길이(초) 단위 조각으로 나눈다."""
    import tempfile

    source = Path(mp3_path).resolve()

    if not source.exists():
        raise FileNotFoundError(f"Audio file not found: {source}")

    tmp_dir = Path(tempfile.gettempdir())
    prefix = f"{source.stem}_seg_"

    for leftover in tmp_dir.glob(f"{prefix}*.mp3"):
        leftover.unlink(missing_ok=True)

    output_pattern = tmp_dir / f"{prefix}%03d.mp3"

    command = [
        get_ffmpeg_path(),
        "-y",
        "-i",
        str(source),
        "-f",
        "segment",
        "-segment_time",
        str(segment_seconds),
        "-c",
        "copy",
        str(output_pattern),
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    parts = sorted(tmp_dir.glob(f"{prefix}*.mp3"))

    if result.returncode != 0 or not parts:
        detail = (result.stderr or "").strip().splitlines()[-1:] or ["unknown error"]
        raise RuntimeError(f"오디오 분할에 실패했습니다: {detail[0]}")

    return parts
