"""장시간 Job(전사·추출) 공통 상태 헬퍼."""

from __future__ import annotations

from datetime import datetime, timedelta

STALE_TRANSCRIBING_MINUTES = 12
DONE_TEXT_STEP_STATUSES = {"transcribed", "completed", "summarizing"}


def parse_job_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def transcribing_is_stale(job: dict) -> bool:
    if job.get("status") != "transcribing":
        return False

    updated_at = parse_job_time(job.get("updated_at"))
    if updated_at is None:
        return True

    return datetime.now() - updated_at > timedelta(minutes=STALE_TRANSCRIBING_MINUTES)
