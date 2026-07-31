from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.services.session_config import DEFAULT_SLICE_MINUTES, validate_slice_minutes
from app.services.session_service import (
    END_REASONS,
    SESSION_TYPES,
    add_segment_upload,
    complete_meeting_session,
    create_meeting_session,
    get_meeting_session,
    list_meeting_sessions,
)
from app.services.session_pipeline import process_segment_job

from app.services.upload_config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE, UPLOAD_DIR

router = APIRouter(prefix="/api/sessions", tags=["Sessions"])


class CreateSessionRequest(BaseModel):
    title: str = Field(default="", description="세션 제목")
    session_type: str = Field(default="general_meeting")
    segment_slice_minutes: int = Field(default=DEFAULT_SLICE_MINUTES)


@router.post("")
def start_session(body: CreateSessionRequest):
    if body.session_type not in SESSION_TYPES:
        raise HTTPException(
            status_code=400,
            detail="session_type은 general_meeting 또는 legal_meeting만 가능합니다.",
        )

    if body.segment_slice_minutes != DEFAULT_SLICE_MINUTES:
        raise HTTPException(
            status_code=400,
            detail=(
                f"segment_slice_minutes는 서버 설정값 {DEFAULT_SLICE_MINUTES}분과 "
                "같아야 합니다. (backend/.env SEGMENT_SLICE_MINUTES 확인)"
            ),
        )

    try:
        validate_slice_minutes(body.segment_slice_minutes)
        session = create_meeting_session(
            title=body.title,
            session_type=body.session_type,
            segment_slice_minutes=body.segment_slice_minutes,
        )
        return {"message": "세션이 시작되었습니다.", "session": session}
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("")
def get_sessions(limit: int = 50, offset: int = 0):
    return list_meeting_sessions(limit=limit, offset=offset)


@router.get("/{session_id}")
def get_session(session_id: str):
    session = get_meeting_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return session


@router.post("/{session_id}/segments")
async def upload_segment(
    session_id: str,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    recording_duration_sec: int | None = Form(default=None),
    end_reason: str = Form(default="manual"),
    segment_started_at: str | None = Form(default=None),
):
    if end_reason not in END_REASONS:
        raise HTTPException(
            status_code=400,
            detail="end_reason은 manual, auto_30min, session_end 중 하나여야 합니다.",
        )

    original_filename = file.filename or ""
    if not original_filename:
        raise HTTPException(status_code=400, detail="파일명이 없습니다.")

    file_extension = Path(original_filename).suffix.lower()
    if file_extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="지원하지 않는 파일 형식입니다.")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    from uuid import uuid4

    save_filename = f"{uuid4()}{file_extension}"
    save_path = UPLOAD_DIR / save_filename
    total_size = 0

    try:
        with open(save_path, "wb") as buffer:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                total_size += len(chunk)
                if total_size > MAX_FILE_SIZE:
                    buffer.close()
                    save_path.unlink(missing_ok=True)
                    raise HTTPException(status_code=400, detail="파일 크기가 200MB를 초과합니다.")
                buffer.write(chunk)

        if total_size == 0:
            save_path.unlink(missing_ok=True)
            raise HTTPException(status_code=400, detail="빈 파일은 업로드할 수 없습니다.")
    except HTTPException:
        raise
    except Exception as error:
        save_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"파일 저장 실패: {error}") from error

    try:
        result = add_segment_upload(
            session_id,
            original_filename=original_filename,
            saved_filename=save_filename,
            saved_path=str(save_path),
            file_extension=file_extension,
            content_type=file.content_type,
            size=total_size,
            recording_duration_sec=recording_duration_sec,
            end_reason=end_reason,
            started_at=segment_started_at,
        )
    except ValueError as error:
        save_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(error)) from error

    background_tasks.add_task(
        process_segment_job,
        result["job"]["job_id"],
        session_type=result.get("session_type", "general_meeting"),
    )

    return {
        "message": f"구간 {result['seq']} 업로드 완료",
        **result,
    }


@router.post("/{session_id}/complete")
def finish_session(session_id: str):
    session = complete_meeting_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    return {"message": "세션이 종료되었습니다.", "session": session}
