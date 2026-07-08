"""Phase B — Meeting Session / 30분 Segment."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app.db.models import Job, MeetingSegment, MeetingSession
from app.db.session import get_db
from app.services.job_store import create_job
from app.services.session_config import DEFAULT_SLICE_MINUTES, validate_slice_minutes

SESSION_TYPES = {"general_meeting", "legal_meeting"}
END_REASONS = {"manual", "auto_30min", "session_end"}


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _segment_to_dict(segment: MeetingSegment, job: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "segment_id": segment.id,
        "session_id": segment.session_id,
        "seq": segment.seq,
        "slice_index": segment.slice_index,
        "job_id": segment.job_id,
        "recording_duration_sec": segment.recording_duration_sec,
        "end_reason": segment.end_reason,
        "review_status": segment.review_status,
        "started_at": segment.started_at,
        "ended_at": segment.ended_at,
        "created_at": segment.created_at,
        "job": job,
    }


def _session_to_dict(session: MeetingSession, *, include_segments: bool = False) -> dict[str, Any]:
    from app.services.job_store import job_to_dict

    data: dict[str, Any] = {
        "session_id": session.id,
        "title": session.title,
        "session_type": session.session_type,
        "status": session.status,
        "segment_slice_minutes": session.segment_slice_minutes,
        "segment_count": len(session.segments),
        "created_at": session.created_at,
        "updated_at": session.updated_at,
        "completed_at": session.completed_at,
    }

    if include_segments:
        segments: list[dict[str, Any]] = []
        for segment in sorted(session.segments, key=lambda item: item.seq):
            job_dict = job_to_dict(segment.job) if segment.job else None
            segments.append(_segment_to_dict(segment, job_dict))
        data["segments"] = segments

    return data


def create_meeting_session(
    *,
    title: str,
    session_type: str = "general_meeting",
    segment_slice_minutes: int = DEFAULT_SLICE_MINUTES,
) -> dict[str, Any]:
    if session_type not in SESSION_TYPES:
        raise ValueError(f"Unsupported session_type: {session_type}")

    validate_slice_minutes(segment_slice_minutes)

    session_id = uuid4().hex
    now = _now_iso()
    normalized_title = title.strip() or f"녹음 세션 {now[:16]}"

    with get_db() as db:
        session = MeetingSession(
            id=session_id,
            title=normalized_title,
            session_type=session_type,
            status="recording",
            segment_slice_minutes=segment_slice_minutes,
            created_at=now,
            updated_at=now,
        )
        db.add(session)
        db.flush()
        db.refresh(session, attribute_names=["segments"])
        return _session_to_dict(session, include_segments=True)


def get_meeting_session(session_id: str) -> dict[str, Any] | None:
    with get_db() as db:
        session = db.scalar(
            select(MeetingSession)
            .options(
                joinedload(MeetingSession.segments).joinedload(MeetingSegment.job).joinedload(Job.artifacts)
            )
            .where(MeetingSession.id == session_id)
        )
        if not session:
            return None
        return _session_to_dict(session, include_segments=True)


def list_meeting_sessions(*, limit: int = 50, offset: int = 0) -> dict[str, Any]:
    with get_db() as db:
        total = db.scalar(select(func.count()).select_from(MeetingSession)) or 0
        rows = db.scalars(
            select(MeetingSession)
            .options(joinedload(MeetingSession.segments))
            .order_by(MeetingSession.created_at.desc())
            .offset(offset)
            .limit(limit)
        ).all()

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "sessions": [_session_to_dict(row) for row in rows],
        }


def add_segment_upload(
    session_id: str,
    *,
    original_filename: str,
    saved_filename: str,
    saved_path: str,
    file_extension: str,
    content_type: str | None,
    size: int,
    recording_duration_sec: int | None,
    end_reason: str,
    started_at: str | None = None,
) -> dict[str, Any]:
    if end_reason not in END_REASONS:
        raise ValueError(f"Unsupported end_reason: {end_reason}")

    job = create_job(
        original_filename=original_filename,
        saved_filename=saved_filename,
        saved_path=saved_path,
        file_extension=file_extension,
        content_type=content_type,
        size=size,
        source_type="browser_record",
        recording_duration_sec=recording_duration_sec,
    )

    now = _now_iso()
    segment_id = uuid4().hex

    with get_db() as db:
        session = db.scalar(
            select(MeetingSession)
            .options(joinedload(MeetingSession.segments))
            .where(MeetingSession.id == session_id)
        )
        if not session:
            raise ValueError("Session not found.")

        if session.status != "recording":
            raise ValueError("이미 종료된 세션에는 구간을 추가할 수 없습니다.")

        seq = len(session.segments) + 1
        segment = MeetingSegment(
            id=segment_id,
            session_id=session_id,
            job_id=job["job_id"],
            seq=seq,
            slice_index=seq,
            recording_duration_sec=recording_duration_sec,
            end_reason=end_reason,
            review_status="pending",
            started_at=started_at,
            ended_at=now,
            created_at=now,
        )
        db.add(segment)
        session.updated_at = now
        db.flush()

        return {
            "segment": _segment_to_dict(segment, job),
            "job": job,
            "session_id": session_id,
            "session_type": session.session_type,
            "seq": seq,
        }


def complete_meeting_session(session_id: str) -> dict[str, Any] | None:
    with get_db() as db:
        session = db.scalar(
            select(MeetingSession)
            .options(
                joinedload(MeetingSession.segments).joinedload(MeetingSegment.job).joinedload(Job.artifacts)
            )
            .where(MeetingSession.id == session_id)
        )
        if not session:
            return None

        now = _now_iso()
        session.status = "completed"
        session.completed_at = now
        session.updated_at = now
        db.flush()
        return _session_to_dict(session, include_segments=True)
