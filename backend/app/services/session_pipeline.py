"""세션 구간 업로드 후 전사·요약 파이프라인 (백그라운드)."""

from __future__ import annotations

import logging

from app.services.job_store import (
    get_job,
    save_job_dialogue,
    save_job_summary,
    save_job_transcript,
    update_job_status,
)
from app.services.media_service import ensure_transcription_source
from app.services.speaker_service import separate_speakers
from app.services.summary_service import generate_summary
from app.services.transcription_service import transcribe_audio_file

logger = logging.getLogger(__name__)


def _summary_type_for_session(session_type: str) -> str:
    if session_type == "legal_meeting":
        return "legal_scenario"
    return "meeting"


def run_job_transcribe(job_id: str) -> dict | None:
    job = get_job(job_id)
    if not job:
        raise ValueError("작업 정보를 찾을 수 없습니다.")

    if job.get("transcript"):
        return job

    update_job_status(job_id, "transcribing")
    transcription_source = ensure_transcription_source(job)
    transcript = transcribe_audio_file(transcription_source)
    updated = save_job_transcript(job_id, transcript)
    if not updated:
        raise ValueError("전사 저장에 실패했습니다.")

    try:
        dialogue = separate_speakers(transcript)
        dialogue_job = save_job_dialogue(job_id, dialogue)
        if dialogue_job:
            updated = dialogue_job
    except Exception:
        logger.warning("화자 구분 실패 job_id=%s", job_id, exc_info=True)

    return updated


def run_job_summarize(job_id: str, *, session_type: str = "general_meeting") -> dict | None:
    job = get_job(job_id)
    if not job:
        raise ValueError("작업 정보를 찾을 수 없습니다.")

    transcript = job.get("transcript")
    if not transcript:
        raise ValueError("전사 결과가 없습니다. 먼저 전사를 실행하세요.")

    if job.get("summary_type"):
        return job

    summary_type = _summary_type_for_session(session_type)
    update_job_status(job_id, "summarizing")
    summary_result = generate_summary(transcript, summary_type)

    updated = save_job_summary(
        job_id,
        summary_type=summary_result["summary_type"],
        summary=summary_result["summary"],
        decisions=summary_result["decisions"],
        tasks=summary_result["tasks"],
        assignees=summary_result["assignees"],
        summary_model=summary_result.get("summary_model"),
        legal_scenario=summary_result.get("legal_scenario"),
    )
    update_job_status(job_id, "completed")
    return updated


def process_segment_job(job_id: str, *, session_type: str = "general_meeting") -> None:
    """구간 업로드 직후 백그라운드 전사·요약 (실패해도 업로드는 유지)."""
    try:
        job = run_job_transcribe(job_id)
        if job and not job.get("summary_type"):
            run_job_summarize(job_id, session_type=session_type)
    except Exception:
        logger.exception("segment pipeline failed job_id=%s", job_id)
        try:
            update_job_status(job_id, "failed", error_message="세션 구간 자동 처리 실패")
        except Exception:
            logger.exception("failed to mark job failed job_id=%s", job_id)
