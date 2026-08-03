import logging
import threading

from pydantic import BaseModel, Field

from fastapi import APIRouter, HTTPException

from app.services.job_store import get_job, load_job_from_disk, update_job_status
from app.services.summarize_runner import (
    is_summarize_running,
    run_job_summarize_background,
)
from app.services.summary_service import ALLOWED_SUMMARY_TYPES

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/jobs", tags=["Summary"])


class SummarizeRequest(BaseModel):
    summary_type: str = Field(
        default="basic",
        description="basic | meeting | decision | presentation | legal_scenario",
    )


def _slim_job(job: dict) -> dict:
    """수락 응답용 — transcript 등 대용량 필드 제외."""
    return {
        "job_id": job.get("job_id") or job.get("id"),
        "status": job.get("status"),
        "source_type": job.get("source_type"),
        "original_filename": job.get("original_filename"),
        "summary_type": job.get("summary_type"),
        "summary_model": job.get("summary_model"),
        "error_message": job.get("error_message"),
        "created_at": job.get("created_at"),
        "updated_at": job.get("updated_at"),
        "has_transcript": bool(job.get("transcript") or job.get("transcript_path")),
    }


@router.post("/{job_id}/summarize")
async def summarize_job(job_id: str, body: SummarizeRequest):
    logger.info("summarize accept start job_id=%s type=%s", job_id, body.summary_type)

    job = get_job(job_id) or load_job_from_disk(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    transcript = job.get("transcript")

    if not transcript:
        raise HTTPException(
            status_code=400,
            detail="텍스트가 없습니다. 먼저 변환 또는 문서 추출을 실행하세요.",
        )

    if body.summary_type not in ALLOWED_SUMMARY_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported summary type. Use basic, meeting, decision, presentation, or legal_scenario.",
        )

    if is_summarize_running(job_id):
        logger.info("summarize already running job_id=%s", job_id)
        return {
            "message": "요약·법률 보고서 생성이 진행 중입니다. 수 분 걸릴 수 있습니다.",
            "job": _slim_job(job),
            "accepted": True,
        }

    update_job_status(job_id, "summarizing")

    # 장시간 gpt-5 작업은 BackgroundTasks보다 명시적 스레드가 안정적
    worker = threading.Thread(
        target=run_job_summarize_background,
        args=(job_id, body.summary_type),
        name=f"summarize-{job_id[:8]}",
        daemon=True,
    )
    worker.start()
    logger.info("summarize thread started job_id=%s", job_id)

    refreshed_job = get_job(job_id) or job

    return {
        "message": "요약·법률 보고서 생성을 시작했습니다. 완료까지 수 분 걸릴 수 있습니다.",
        "job": _slim_job(refreshed_job),
        "accepted": True,
    }
