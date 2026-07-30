from fastapi import APIRouter, BackgroundTasks, HTTPException

from app.services.document_extract_runner import run_document_extract
from app.services.job_async_utils import DONE_TEXT_STEP_STATUSES, transcribing_is_stale
from app.services.job_store import get_job, update_job_status

router = APIRouter(prefix="/api/jobs", tags=["Document Extraction"])


@router.post("/{job_id}/extract")
def extract_job_documents(job_id: str, background_tasks: BackgroundTasks):
    job = get_job(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="작업 정보를 찾을 수 없습니다.")

    if job.get("source_type") not in {"document_upload", "batch_upload"}:
        raise HTTPException(
            status_code=400,
            detail="문서·혼합 업로드 작업만 텍스트 추출할 수 있습니다.",
        )

    input_documents = job.get("input_documents") or {}
    files = input_documents.get("files") or []

    if not files:
        raise HTTPException(status_code=400, detail="저장된 문서 파일이 없습니다.")

    status = job.get("status")

    if status in DONE_TEXT_STEP_STATUSES and job.get("transcript_path"):
        return {
            "message": "이미 문서 텍스트 추출이 완료되었습니다.",
            "job": job,
            "accepted": False,
        }

    if status == "transcribing" and not transcribing_is_stale(job):
        in_progress = (
            "혼합 파일"
            if job.get("source_type") == "batch_upload"
            else "문서 텍스트 추출"
        )
        return {
            "message": f"{in_progress} 처리가 진행 중입니다. OCR·전사에는 수 분 걸릴 수 있습니다.",
            "job": job,
            "accepted": True,
        }

    update_job_status(job_id, "transcribing")
    background_tasks.add_task(run_document_extract, job_id)

    refreshed_job = get_job(job_id)
    if not refreshed_job:
        raise HTTPException(status_code=404, detail="작업 정보를 찾을 수 없습니다.")

    return {
        "message": "문서 텍스트 추출을 시작했습니다. OCR 처리에는 수 분 걸릴 수 있습니다.",
        "job": refreshed_job,
        "accepted": True,
    }
