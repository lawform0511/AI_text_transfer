"""세션 구간(슬라이스) 길이 — 환경 변수로 테스트 시 변경 가능."""

import os

MIN_SLICE_MINUTES = 1
MAX_SLICE_MINUTES = 180


def _parse_slice_minutes(raw: str | None, *, default: int = 30) -> int:
    if raw is None or not str(raw).strip():
        return default
    try:
        value = int(str(raw).strip())
    except ValueError as error:
        raise ValueError("SEGMENT_SLICE_MINUTES는 정수(분)여야 합니다.") from error
    validate_slice_minutes(value)
    return value


def validate_slice_minutes(minutes: int) -> None:
    if not MIN_SLICE_MINUTES <= minutes <= MAX_SLICE_MINUTES:
        raise ValueError(
            f"segment_slice_minutes는 {MIN_SLICE_MINUTES}~{MAX_SLICE_MINUTES}분 사이여야 합니다."
        )


DEFAULT_SLICE_MINUTES = _parse_slice_minutes(os.getenv("SEGMENT_SLICE_MINUTES"))
