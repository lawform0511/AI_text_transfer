from fastapi import APIRouter, HTTPException

from app.services.media_service import ensure_transcription_source
from app.services.job_store import (
    get_job,
    save_job_dialogue,
    save_job_transcript,
    update_job_status,
)
from app.services.speaker_service import separate_speakers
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

        transcription_source = ensure_transcription_source(job)
        transcript = transcribe_audio_file(transcription_source)

        updated_job = save_job_transcript(job_id, transcript)

        if not updated_job:
            raise HTTPException(status_code=404, detail="작업 정보를 찾을 수 없습니다.")

        # 화자 구분(GPT 추정)은 실패해도 전사 결과는 유지되도록 best-effort로 처리한다.
        try:
            dialogue = separate_speakers(transcript)
            dialogue_job = save_job_dialogue(job_id, dialogue)
            if dialogue_job:
                updated_job = dialogue_job
        except Exception:
            pass

        return {
            "message": "텍스트 변환 성공",
            "job": updated_job,
        }

    except Exception as error:
        error_message = str(error)
        update_job_status(job_id, "failed", error_message=error_message)

        raise HTTPException(
            status_code=500,
            detail=error_message,
        )