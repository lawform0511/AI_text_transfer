"""문서 텍스트 추출 백그라운드 실행."""

from __future__ import annotations

from app.services.batch_extraction_service import extract_batch_bundle
from app.services.document_extraction_service import extract_documents_bundle
from app.services.job_store import get_job, save_job_transcript, update_job_status


def run_document_extract(job_id: str) -> None:
    """OCR 등 장시간 작업 — BackgroundTasks(스레드풀)에서 실행."""
    try:
        job = get_job(job_id)
        if not job:
            return

        source_type = job.get("source_type")
        if source_type not in {"document_upload", "batch_upload"}:
            update_job_status(
                job_id,
                "failed",
                error_message="문서·혼합 업로드 작업만 텍스트 추출할 수 있습니다.",
            )
            return

        input_documents = job.get("input_documents") or {}
        files = input_documents.get("files") or []
        if not files:
            update_job_status(
                job_id,
                "failed",
                error_message="저장된 파일이 없습니다.",
            )
            return

        if source_type == "batch_upload":
            transcript = extract_batch_bundle(files)
        else:
            transcript = extract_documents_bundle(files)
        save_job_transcript(job_id, transcript)
    except Exception as error:
        update_job_status(job_id, "failed", error_message=str(error))
