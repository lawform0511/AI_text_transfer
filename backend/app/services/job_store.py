from datetime import datetime
from typing import Any
from uuid import uuid4

JobStatus = str

ALLOWED_STATUSES = {
    "uploaded",
    "transcribing",
    "summarizing",
    "generating_documents",
    "completed",
    "failed",
}

# MVP 단계에서는 DB 대신 메모리에 작업 상태를 저장한다.
# 서버를 재시작하면 데이터는 사라진다.
JOB_STORE: dict[str, dict[str, Any]] = {}


def create_job(
    *,
    original_filename: str,
    saved_filename: str,
    saved_path: str,
    file_extension: str,
    content_type: str | None,
    size: int,
) -> dict[str, Any]:
    job_id = uuid4().hex
    now = datetime.now().isoformat(timespec="seconds")

    job = {
        "job_id": job_id,
        "status": "uploaded",
        "original_filename": original_filename,
        "saved_filename": save_filename,
        "saved_path": save_path,
        "file_extension": file_extension,
        "content_type": content_type,
        "size": size,
        "created_at": now,
        "updated_at": now,
        "error_message": None,
        "transcription": None,
        "transcription_complete_at": None,
    }

    JOB_STORE[job_id] = job
    return job


def get_job(job_id: str) -> dict[str, Any] | None:
    return JOB_STORE.get(job_id)


def update_job_status(
    job_id: str,
    status: JobStatus,
    *,
    error_message: str | None = None,
) -> dict[str, Any] | None:
    if status not in ALLOWED_STATUSES:
        raise ValueError(f"허용되지 않는 작업 상태입니다: {status}")

    job = JOB_STORE.get(job_id)

    if not job:
        return None

    job["status"] = status
    job["updated_at"] = datetime.now().isoformat(timespec="seconds")
    job["error_message"] = error_message

    return job

def save_job_transcript(job_id: str, transcript: str) -> dict[str, Any] | None:
    job = JOB_STORE.get(job_id)

    if not job:
        return None

    now = datetime.now().isoformat(timespec="seconds")

    job["status"] = "completed"
    job["transcript"] = transcript
    job["transcript_completed_at"] = now
    job["updated_at"] = now
    job["error_message"] = None

    return job