"""요약·법률 보고서 백그라운드 실행."""

from __future__ import annotations

from app.services.job_store import get_job, save_job_summary, update_job_status
from app.services.summary_service import generate_summary

# 프로세스 내 실행 중 표시. 재시작 후 비어 있어 stale summarizing을 재시작할 수 있다.
_active_summarize_jobs: set[str] = set()


def is_summarize_running(job_id: str) -> bool:
    return job_id in _active_summarize_jobs


def run_job_summarize_background(job_id: str, summary_type: str) -> None:
    """장시간 법률 파이프라인 등 — 백그라운드 스레드에서 실행."""
    import logging

    logger = logging.getLogger(__name__)

    if job_id in _active_summarize_jobs:
        logger.warning("summarize skip already active job_id=%s", job_id)
        return

    _active_summarize_jobs.add(job_id)
    logger.info("summarize worker start job_id=%s type=%s", job_id, summary_type)
    try:
        job = get_job(job_id)
        if not job:
            return

        transcript = job.get("transcript")
        if not transcript:
            update_job_status(
                job_id,
                "failed",
                error_message="텍스트가 없습니다. 먼저 변환 또는 문서 추출을 실행하세요.",
            )
            return

        input_mode = (
            "document"
            if job.get("source_type") in {"document_upload", "batch_upload"}
            else "transcript"
        )

        summary_result = generate_summary(
            transcript,
            summary_type,
            input_mode=input_mode,
        )

        save_job_summary(
            job_id,
            summary_type=summary_result["summary_type"],
            summary=summary_result["summary"],
            decisions=summary_result["decisions"],
            tasks=summary_result["tasks"],
            assignees=summary_result["assignees"],
            summary_model=summary_result["model"],
            legal_scenario=summary_result.get("legal_scenario"),
        )
        logger.info(
            "summarize worker done job_id=%s model=%s",
            job_id,
            summary_result.get("model"),
        )
    except Exception as error:
        logger.exception("summarize worker failed job_id=%s", job_id)
        update_job_status(job_id, "failed", error_message=str(error))
    finally:
        _active_summarize_jobs.discard(job_id)
