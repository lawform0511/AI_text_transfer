"""Phase C — 관제(Admin) 대시보드용 조회·검수 상태."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app.db.models import Job, MeetingSegment, MeetingSession
from app.db.session import get_db
from app.services.job_store import job_to_dict
from app.services.review_workflow import REVIEW_STATUSES, REVIEW_STATUS_LABELS, validate_review_transition


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _segment_admin_dict(segment: MeetingSegment, *, include_job: bool = False) -> dict[str, Any]:
    job = job_to_dict(segment.job) if include_job and segment.job else None
    return {
        "segment_id": segment.id,
        "session_id": segment.session_id,
        "seq": segment.seq,
        "slice_index": segment.slice_index,
        "job_id": segment.job_id,
        "recording_duration_sec": segment.recording_duration_sec,
        "end_reason": segment.end_reason,
        "review_status": segment.review_status,
        "review_status_label": REVIEW_STATUS_LABELS.get(segment.review_status, segment.review_status),
        "started_at": segment.started_at,
        "ended_at": segment.ended_at,
        "created_at": segment.created_at,
        "job_status": segment.job.status if segment.job else None,
        "has_transcript": bool(
            segment.job
            and any(a.artifact_kind == "transcript" and a.content_text for a in segment.job.artifacts)
        ),
        "has_summary": bool(segment.job and segment.job.summary_type),
        "summary_type": segment.job.summary_type if segment.job else None,
        "job": job,
    }


def _session_admin_dict(session: MeetingSession, *, include_segments: bool = False) -> dict[str, Any]:
    segments = sorted(session.segments, key=lambda item: item.seq)
    review_counts: dict[str, int] = {status: 0 for status in REVIEW_STATUSES}
    for segment in segments:
        review_counts[segment.review_status] = review_counts.get(segment.review_status, 0) + 1

    data: dict[str, Any] = {
        "session_id": session.id,
        "title": session.title,
        "session_type": session.session_type,
        "status": session.status,
        "segment_slice_minutes": session.segment_slice_minutes,
        "segment_count": len(segments),
        "review_counts": review_counts,
        "created_at": session.created_at,
        "updated_at": session.updated_at,
        "completed_at": session.completed_at,
    }

    if include_segments:
        data["segments"] = [
            _segment_admin_dict(segment, include_job=True) for segment in segments
        ]

    return data


def get_admin_overview() -> dict[str, Any]:
    with get_db() as db:
        session_total = db.scalar(select(func.count()).select_from(MeetingSession)) or 0
        recording = (
            db.scalar(
                select(func.count()).select_from(MeetingSession).where(MeetingSession.status == "recording")
            )
            or 0
        )
        completed = (
            db.scalar(
                select(func.count()).select_from(MeetingSession).where(MeetingSession.status == "completed")
            )
            or 0
        )
        segment_total = db.scalar(select(func.count()).select_from(MeetingSegment)) or 0

        review_rows = db.execute(
            select(MeetingSegment.review_status, func.count())
            .group_by(MeetingSegment.review_status)
        ).all()
        review_by_status = {row[0]: row[1] for row in review_rows}

        pending_segments = review_by_status.get("pending", 0)
        in_review_segments = review_by_status.get("in_review", 0)

        return {
            "sessions_total": session_total,
            "sessions_recording": recording,
            "sessions_completed": completed,
            "segments_total": segment_total,
            "segments_pending_review": pending_segments,
            "segments_in_review": in_review_segments,
            "review_by_status": review_by_status,
        }


def list_admin_sessions(
    *,
    status: str | None = None,
    session_type: str | None = None,
    review_status: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    if review_status and review_status not in REVIEW_STATUSES:
        raise ValueError(f"Unsupported review_status: {review_status}")

    with get_db() as db:
        query = select(MeetingSession).options(joinedload(MeetingSession.segments))

        if status:
            query = query.where(MeetingSession.status == status)
        if session_type:
            query = query.where(MeetingSession.session_type == session_type)

        rows = db.scalars(
            query.order_by(MeetingSession.created_at.desc())
        ).unique().all()

        if review_status:
            rows = [
                session
                for session in rows
                if any(segment.review_status == review_status for segment in session.segments)
            ]

        total = len(rows)
        page = rows[offset : offset + limit]

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "sessions": [_session_admin_dict(row) for row in page],
        }


def get_admin_session(session_id: str) -> dict[str, Any] | None:
    with get_db() as db:
        session = db.scalar(
            select(MeetingSession)
            .options(
                joinedload(MeetingSession.segments)
                .joinedload(MeetingSegment.job)
                .joinedload(Job.artifacts)
            )
            .where(MeetingSession.id == session_id)
        )
        if not session:
            return None
        return _session_admin_dict(session, include_segments=True)


def get_admin_segment(segment_id: str) -> dict[str, Any] | None:
    with get_db() as db:
        segment = db.scalar(
            select(MeetingSegment)
            .options(joinedload(MeetingSegment.job).joinedload(Job.artifacts))
            .where(MeetingSegment.id == segment_id)
        )
        if not segment:
            return None

        session = db.scalar(
            select(MeetingSession).where(MeetingSession.id == segment.session_id)
        )

        return {
            "segment": _segment_admin_dict(segment, include_job=True),
            "session": {
                "session_id": session.id,
                "title": session.title,
                "session_type": session.session_type,
                "status": session.status,
            }
            if session
            else None,
        }


def update_segment_review_status(segment_id: str, review_status: str) -> dict[str, Any] | None:
    if review_status not in REVIEW_STATUSES:
        raise ValueError(f"Unsupported review_status: {review_status}")

    with get_db() as db:
        segment = db.scalar(
            select(MeetingSegment)
            .options(joinedload(MeetingSegment.job).joinedload(Job.artifacts))
            .where(MeetingSegment.id == segment_id)
        )
        if not segment:
            return None

        validate_review_transition(segment.review_status, review_status)

        now = _now_iso()
        segment.review_status = review_status

        if review_status == "approved":
            segment.approved_at = now
        elif review_status in {"pending", "in_review"}:
            segment.approved_at = None

        session = db.scalar(select(MeetingSession).where(MeetingSession.id == segment.session_id))
        if session:
            session.updated_at = now

        db.flush()
        return _segment_admin_dict(segment, include_job=True)
