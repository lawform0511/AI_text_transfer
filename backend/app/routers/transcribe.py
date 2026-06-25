from fastapi import APIRouter, HTTPException

from app.services.job_store import get_job, save_job_transcript, update_job_status
from app.services.transcription_service import transcribe_audio_file

router = APIRouter(prefix="/api/jobs", tags=["Transcription"])


@router.post("/{job_id}/transcribe")
def transcribe_job_audio(job_id: str):
    job = get_job(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="작업 정보를 찾을 수 없습니다.")

    saved_path = job.get("saved_path")

    if not saved_path:
        raise HTTPException(status_code=400, detail="저장된 파일 경로가 없습니다.")

    try:
        update_job_status(job_id, "transcribing")

        transcript = transcribe_audio_file(saved_path)

        updated_job = save_job_transcript(job_id, transcript)

        if not updated_job:
            raise HTTPException(status_code=404, detail="작업 정보를 찾을 수 없습니다.")

        return {
            "message": "텍스트 변환 성공",
            "job": updated_job,
        }

    except Exception as error:
        update_job_status(job_id, "failed", error_message=str(error))

        raise HTTPException(
            status_code=500,
            detail=f"텍스트 변환 중 오류가 발생했습니다: {str(error)}",
        )