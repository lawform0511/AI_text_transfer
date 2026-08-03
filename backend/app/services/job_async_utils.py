"""장시간 Job(전사·추출·요약) 공통 상태 헬퍼."""

from __future__ import annotations

from datetime import datetime, timedelta

STALE_TRANSCRIBING_MINUTES = 12
# 법률 gpt-5 파이프라인은 10~30분 걸릴 수 있음. 그 이상은 죽은 요청으로 본다.
STALE_SUMMARIZING_MINUTES = 45
DONE_TEXT_STEP_STATUSES = {"transcribed", "completed", "summarizing"}


def parse_job_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    # DB/ISO 혼용 대비 — naive로 맞춰 비교
    if parsed.tzinfo is not None:
        return parsed.replace(tzinfo=None)
    return parsed


def transcribing_is_stale(job: dict) -> bool:
    if job.get("status") != "transcribing":
        return False

    updated_at = parse_job_time(job.get("updated_at"))
    if updated_at is None:
        return True

    return datetime.utcnow() - updated_at > timedelta(minutes=STALE_TRANSCRIBING_MINUTES)


def summarizing_is_stale(job: dict) -> bool:
    if job.get("status") != "summarizing":
        return False

    updated_at = parse_job_time(job.get("updated_at"))
    if updated_at is None:
        return True

    return datetime.utcnow() - updated_at > timedelta(minutes=STALE_SUMMARIZING_MINUTES)
