from pydantic import BaseModel, Field

from fastapi import APIRouter, HTTPException

from app.services.job_store import (
    get_job,
    load_job_from_disk,
    save_job_summary,
    update_job_status,
)
from app.services.summary_service import ALLOWED_SUMMARY_TYPES, generate_summary

router = APIRouter(prefix="/api/jobs", tags=["Summary"])


class SummarizeRequest(BaseModel):
    summary_type: str = Field(
        default="basic",
        description="basic | meeting | decision | presentation | legal_scenario",
    )


@router.post("/{job_id}/summarize")
def summarize_job(job_id: str, body: SummarizeRequest):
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

    input_mode = (
        "document"
        if job.get("source_type") in {"document_upload", "batch_upload"}
        else "transcript"
    )

    try:
        update_job_status(job_id, "summarizing")

        summary_result = generate_summary(
            transcript,
            body.summary_type,
            input_mode=input_mode,
        )

        updated_job = save_job_summary(
            job_id,
            summary_type=summary_result["summary_type"],
            summary=summary_result["summary"],
            decisions=summary_result["decisions"],
            tasks=summary_result["tasks"],
            assignees=summary_result["assignees"],
            summary_model=summary_result["model"],
            legal_scenario=summary_result.get("legal_scenario"),
        )

        if not updated_job:
            raise HTTPException(status_code=404, detail="Job not found.")

        return {
            "message": "Summary generated successfully",
            "job": updated_job,
        }

    except Exception as error:
        update_job_status(job_id, "failed", error_message=str(error))

        raise HTTPException(
            status_code=500,
            detail=str(error),
        )
