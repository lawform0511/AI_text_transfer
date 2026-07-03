import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg

# OpenAI Whisper의 파일당 25MB 제한. 여유를 두고 24MB를 기준으로 삼는다.
MAX_WHISPER_BYTES = 24 * 1024 * 1024
# 조각당 길이(초). 16kHz 모노 64kbps 기준 10분 ≒ 약 4.8MB로 제한 안에 넉넉히 들어간다.
SEGMENT_SECONDS = 600


def get_ffmpeg_path() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def convert_to_whisper_mp3(source_path: str) -> Path:
    """업로드된 오디오를 Whisper 친화적인 16kHz 모노 mp3로 변환한다.

    확장자만 .m4a인 3gp/3gpp 등 컨테이너 문제를 근본적으로 해결하고,
    16kHz 모노로 다운샘플링해 OpenAI의 25MB 파일 제한도 완화한다.
    변환된 임시 파일 경로를 반환하며, 호출한 쪽에서 사용 후 삭제한다.
    """
    source = Path(source_path).resolve()

    if not source.exists():
        raise FileNotFoundError(f"Audio file not found: {source}")

    tmp_dir = Path(tempfile.gettempdir())
    output_path = tmp_dir / f"{source.stem}_whisper.mp3"

    command = [
        get_ffmpeg_path(),
        "-y",              # 기존 파일 덮어쓰기
        "-i", str(source),
        "-vn",             # 영상 트랙 제거(영상 파일 대비)
        "-ac", "1",        # 모노
        "-ar", "16000",    # 16kHz
        "-b:a", "64k",     # 음성용 저용량 비트레이트
        "-f", "mp3",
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

    return output_path


def split_audio(mp3_path: str, segment_seconds: int = SEGMENT_SECONDS) -> list[Path]:
    """mp3를 지정한 길이(초) 단위 조각으로 나눈다.

    재인코딩 없이(-c copy) 시간 기준으로 잘라 빠르다.
    Whisper 25MB 제한을 넘는 긴 녹음을 여러 조각으로 처리하기 위한 것.
    반환된 조각 파일들은 호출한 쪽에서 사용 후 삭제한다.
    """
    source = Path(mp3_path).resolve()

    if not source.exists():
        raise FileNotFoundError(f"Audio file not found: {source}")

    tmp_dir = Path(tempfile.gettempdir())
    prefix = f"{source.stem}_seg_"

    # 이전 실행에서 남은 조각이 있으면 먼저 정리
    for leftover in tmp_dir.glob(f"{prefix}*.mp3"):
        leftover.unlink(missing_ok=True)

    output_pattern = tmp_dir / f"{prefix}%03d.mp3"

    command = [
        get_ffmpeg_path(),
        "-y",
        "-i", str(source),
        "-f", "segment",
        "-segment_time", str(segment_seconds),
        "-c", "copy",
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
