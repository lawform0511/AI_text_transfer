from fastapi import APIRouter, BackgroundTasks, HTTPException

from app.services.job_async_utils import DONE_TEXT_STEP_STATUSES, transcribing_is_stale
from app.services.job_store import get_job, update_job_status
from app.services.transcription_runner import run_transcription

router = APIRouter(prefix="/api/jobs", tags=["Transcription"])


@router.post("/{job_id}/transcribe")
def transcribe_job_audio(job_id: str, background_tasks: BackgroundTasks):
    job = get_job(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="작업 정보를 찾을 수 없습니다.")

    if not job.get("saved_path"):
        raise HTTPException(status_code=400, detail="저장된 파일 경로가 없습니다.")

    status = job.get("status")

    if status in DONE_TEXT_STEP_STATUSES and job.get("transcript_path"):
        return {
            "message": "이미 텍스트 변환이 완료되었습니다.",
            "job": job,
            "accepted": False,
        }

    if status == "transcribing" and not transcribing_is_stale(job):
        return {
            "message": "텍스트 변환이 진행 중입니다. 긴 파일은 수 분 걸릴 수 있습니다.",
            "job": job,
            "accepted": True,
        }

    update_job_status(job_id, "transcribing")
    background_tasks.add_task(run_transcription, job_id)

    refreshed_job = get_job(job_id)
    if not refreshed_job:
        raise HTTPException(status_code=404, detail="작업 정보를 찾을 수 없습니다.")

    return {
        "message": "텍스트 변환을 시작했습니다. 긴 파일은 수 분 걸릴 수 있습니다.",
        "job": refreshed_job,
        "accepted": True,
    }
