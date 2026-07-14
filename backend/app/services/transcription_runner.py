"""음성·영상 텍스트 변환 백그라운드 실행."""

from __future__ import annotations

from app.services.media_service import ensure_transcription_source
from app.services.job_store import get_job, save_job_dialogue, save_job_transcript, update_job_status
from app.services.speaker_service import separate_speakers
from app.services.transcription_service import transcribe_audio_file


def run_transcription(job_id: str) -> None:
    """Whisper 전사 — BackgroundTasks(스레드풀)에서 실행."""
    try:
        job = get_job(job_id)
        if not job:
            return

        if not job.get("saved_path"):
            update_job_status(
                job_id,
                "failed",
                error_message="저장된 파일 경로가 없습니다.",
            )
            return

        transcription_source = ensure_transcription_source(job)
        transcript = transcribe_audio_file(transcription_source)
        updated_job = save_job_transcript(job_id, transcript)

        if not updated_job:
            update_job_status(job_id, "failed", error_message="작업 정보를 찾을 수 없습니다.")
            return

        try:
            dialogue = separate_speakers(transcript)
            save_job_dialogue(job_id, dialogue)
        except Exception:
            pass
    except Exception as error:
        update_job_status(job_id, "failed", error_message=str(error))
