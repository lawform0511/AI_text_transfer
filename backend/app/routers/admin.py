from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.services.admin_service import (
    get_admin_overview,
    get_admin_segment,
    get_admin_session,
    list_admin_sessions,
    update_segment_review_status,
)
from app.services.delivery_service import (
    get_segment_draft,
    save_segment_draft,
    send_segment_delivery,
)
from app.services.job_store import get_job, job_to_dict, load_job_from_disk
from app.services.media_service import ensure_transcription_source
from app.services.review_workflow import REVIEW_STATUSES
from app.services.session_pipeline import run_job_summarize, run_job_transcribe

router = APIRouter(prefix="/api/admin", tags=["Admin"])

AUDIO_MEDIA_TYPES = {
    ".mp3": "audio/mpeg",
    ".m4a": "audio/mp4",
    ".wav": "audio/wav",
    ".webm": "audio/webm",
    ".ogg": "audio/ogg",
    ".flac": "audio/flac",
}


class UpdateReviewStatusRequest(BaseModel):
    review_status: str = Field(description="pending | in_review | approved | sent")


class SaveDraftRequest(BaseModel):
    draft: dict = Field(description="검수·편집된 요약 JSON")
    review_notes: str | None = Field(default=None)


@router.get("/overview")
def admin_overview():
    return get_admin_overview()


@router.get("/sessions")
def admin_sessions(
    status: str | None = Query(default=None, description="recording | completed"),
    session_type: str | None = Query(default=None, description="general_meeting | legal_meeting"),
    review_status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    try:
        return list_admin_sessions(
            status=status,
            session_type=session_type,
            review_status=review_status,
            limit=limit,
            offset=offset,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/sessions/{session_id}")
def admin_session_detail(session_id: str):
    session = get_admin_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return session


@router.get("/segments/{segment_id}")
def admin_segment_detail(segment_id: str):
    detail = get_admin_segment(segment_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Segment not found.")
    return detail


@router.patch("/segments/{segment_id}/review-status")
def admin_update_review_status(segment_id: str, body: UpdateReviewStatusRequest):
    if body.review_status not in REVIEW_STATUSES:
        raise HTTPException(
            status_code=400,
            detail="review_status는 pending, in_review, approved, sent 중 하나여야 합니다.",
        )

    try:
        segment = update_segment_review_status(segment_id, body.review_status)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    if not segment:
        raise HTTPException(status_code=404, detail="Segment not found.")

    return {"message": "검수 상태가 변경되었습니다.", "segment": segment}


@router.get("/segments/{segment_id}/draft")
def admin_get_draft(segment_id: str):
    draft = get_segment_draft(segment_id)
    if not draft:
        raise HTTPException(status_code=404, detail="Segment not found.")
    return draft


@router.put("/segments/{segment_id}/draft")
def admin_save_draft(segment_id: str, body: SaveDraftRequest):
    try:
        segment = save_segment_draft(
            segment_id,
            draft=body.draft,
            review_notes=body.review_notes,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    if not segment:
        raise HTTPException(status_code=404, detail="Segment not found.")

    return {"message": "검수 초안이 저장되었습니다.", "segment": segment}


@router.post("/segments/{segment_id}/send")
def admin_send_segment(segment_id: str):
    try:
        return send_segment_delivery(segment_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/jobs/{job_id}/transcribe")
def admin_transcribe_job(job_id: str):
    try:
        job = run_job_transcribe(job_id)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error)) from error

    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return {"message": "전사 완료", "job": job}


class AdminSummarizeRequest(BaseModel):
    session_type: str = Field(default="general_meeting")


@router.post("/jobs/{job_id}/summarize")
def admin_summarize_job(job_id: str, body: AdminSummarizeRequest = AdminSummarizeRequest()):
    session_type = body.session_type
    try:
        job = run_job_summarize(job_id, session_type=session_type)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error)) from error

    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return {"message": "요약 완료", "job": job}


@router.get("/jobs/{job_id}/audio")
def admin_job_audio(job_id: str):
    from app.db.session import get_db
    from app.db.models import Job
    from sqlalchemy import select
    from sqlalchemy.orm import joinedload

    with get_db() as db:
        job_row = db.scalar(
            select(Job).options(joinedload(Job.artifacts)).where(Job.id == job_id)
        )
        job = job_to_dict(job_row) if job_row else None

    if not job:
        job = load_job_from_disk(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    try:
        audio_path = ensure_transcription_source(job)
    except Exception as error:
        raise HTTPException(status_code=404, detail=f"오디오 파일을 찾을 수 없습니다: {error}") from error

    path = Path(audio_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="오디오 파일이 존재하지 않습니다.")

    media_type = AUDIO_MEDIA_TYPES.get(path.suffix.lower(), "application/octet-stream")
    return FileResponse(
        path=str(path),
        media_type=media_type,
        filename=job.get("original_filename") or path.name,
    )
