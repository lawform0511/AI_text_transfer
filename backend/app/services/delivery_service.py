"""Phase D — 검수·편집·발송."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.db.models import Job, MeetingSegment, MeetingSession
from app.db.session import get_db
from app.services.job_store import get_job, job_to_dict, save_job_approved_delivery
from app.services.review_workflow import REVIEW_STATUS_LABELS, validate_review_transition


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _segment_dict(segment: MeetingSegment, *, include_job: bool = False) -> dict[str, Any]:
    job = job_to_dict(segment.job) if include_job and segment.job else None
    return {
        "segment_id": segment.id,
        "session_id": segment.session_id,
        "seq": segment.seq,
        "job_id": segment.job_id,
        "review_status": segment.review_status,
        "review_status_label": REVIEW_STATUS_LABELS.get(segment.review_status, segment.review_status),
        "review_notes": segment.review_notes,
        "approved_at": segment.approved_at,
        "sent_at": segment.sent_at,
        "has_draft": bool(segment.approved_summary_json),
        "job": job,
    }


def _fetch_segment(db, segment_id: str) -> MeetingSegment | None:
    return db.scalar(
        select(MeetingSegment)
        .options(joinedload(MeetingSegment.job).joinedload(Job.artifacts))
        .where(MeetingSegment.id == segment_id)
    )


def get_segment_by_job_id(job_id: str) -> dict[str, Any] | None:
    with get_db() as db:
        segment = db.scalar(
            select(MeetingSegment)
            .options(joinedload(MeetingSegment.job).joinedload(Job.artifacts))
            .where(MeetingSegment.job_id == job_id)
        )
        if not segment:
            return None
        return _segment_dict(segment, include_job=False)


def _build_draft_from_job(job: dict[str, Any]) -> dict[str, Any]:
    return {
        "summary_type": job.get("summary_type"),
        "summary": job.get("summary"),
        "decisions": job.get("decisions") or [],
        "tasks": job.get("tasks") or [],
        "assignees": job.get("assignees") or [],
        "legal_scenario": job.get("legal_scenario"),
    }


def get_segment_draft(segment_id: str) -> dict[str, Any] | None:
    with get_db() as db:
        segment = _fetch_segment(db, segment_id)
        if not segment:
            return None

        job = job_to_dict(segment.job) if segment.job else {}
        draft: dict[str, Any] | None = None

        if segment.approved_summary_json:
            try:
                draft = json.loads(segment.approved_summary_json)
            except json.JSONDecodeError:
                draft = None

        if draft is None:
            draft = _build_draft_from_job(job)

        return {
            "segment_id": segment.id,
            "review_status": segment.review_status,
            "review_notes": segment.review_notes,
            "approved_at": segment.approved_at,
            "sent_at": segment.sent_at,
            "draft": draft,
            "source_job_id": segment.job_id,
        }


def save_segment_draft(
    segment_id: str,
    *,
    draft: dict[str, Any],
    review_notes: str | None = None,
) -> dict[str, Any] | None:
    with get_db() as db:
        segment = _fetch_segment(db, segment_id)
        if not segment:
            return None

        if segment.review_status == "sent":
            raise ValueError("이미 발송된 구간은 수정할 수 없습니다.")

        payload = {
            "summary_type": draft.get("summary_type"),
            "summary": str(draft.get("summary", "")).strip(),
            "decisions": draft.get("decisions") or [],
            "tasks": draft.get("tasks") or [],
            "assignees": draft.get("assignees") or [],
            "legal_scenario": draft.get("legal_scenario"),
        }

        segment.approved_summary_json = json.dumps(payload, ensure_ascii=False)
        if review_notes is not None:
            segment.review_notes = review_notes.strip()

        session = db.scalar(select(MeetingSession).where(MeetingSession.id == segment.session_id))
        if session:
            session.updated_at = _now_iso()

        db.flush()
        return _segment_dict(segment, include_job=True)


def transition_review_status(segment_id: str, target_status: str) -> dict[str, Any] | None:
    with get_db() as db:
        segment = _fetch_segment(db, segment_id)
        if not segment:
            return None

        validate_review_transition(segment.review_status, target_status)

        now = _now_iso()
        segment.review_status = target_status

        if target_status == "approved":
            segment.approved_at = now
        elif target_status != "sent":
            if target_status in {"pending", "in_review"}:
                segment.approved_at = None

        session = db.scalar(select(MeetingSession).where(MeetingSession.id == segment.session_id))
        if session:
            session.updated_at = now

        db.flush()
        return _segment_dict(segment, include_job=True)


def send_segment_delivery(segment_id: str) -> dict[str, Any]:
    with get_db() as db:
        segment = _fetch_segment(db, segment_id)
        if not segment:
            raise ValueError("Segment not found.")

        if segment.review_status != "approved":
            raise ValueError("승인(approved) 상태에서만 발송할 수 있습니다.")

        if not segment.approved_summary_json:
            job = job_to_dict(segment.job) if segment.job else {}
            draft = _build_draft_from_job(job)
            segment.approved_summary_json = json.dumps(draft, ensure_ascii=False)

        try:
            payload = json.loads(segment.approved_summary_json)
        except json.JSONDecodeError as error:
            raise ValueError("검수 초안 JSON이 손상되었습니다.") from error

        job = job_to_dict(segment.job) if segment.job else {}
        summary_text = str(payload.get("summary", "")).strip()
        if not summary_text:
            summary_text = str(job.get("summary", "")).strip()
        if not summary_text:
            summary_text = str(job.get("transcript", "")).strip()
        if not summary_text:
            raise ValueError(
                "발송할 내용이 없습니다. 전사·요약을 실행하거나 편집기에 요약을 입력하세요."
            )
        payload["summary"] = summary_text
        if not payload.get("summary_type"):
            payload["summary_type"] = job.get("summary_type") or "basic"
        if payload.get("legal_scenario") is None and job.get("legal_scenario"):
            payload["legal_scenario"] = job.get("legal_scenario")
        segment.approved_summary_json = json.dumps(payload, ensure_ascii=False)

        now = _now_iso()
        job_id = segment.job_id
        segment.review_status = "sent"
        segment.sent_at = now

        session = db.scalar(select(MeetingSession).where(MeetingSession.id == segment.session_id))
        if session:
            session.updated_at = now

        db.flush()

    save_job_approved_delivery(
        job_id,
        delivery_payload=payload,
        sent_at=now,
    )

    with get_db() as db:
        segment = _fetch_segment(db, segment_id)
        if not segment:
            raise ValueError("Segment not found after send.")
        return {
            "message": "사용자에게 발송되었습니다.",
            "segment": _segment_dict(segment, include_job=True),
            "job_id": segment.job_id,
        }


def list_user_deliveries(*, limit: int = 50, offset: int = 0) -> dict[str, Any]:
    with get_db() as db:
        rows = db.scalars(
            select(MeetingSegment)
            .options(
                joinedload(MeetingSegment.job),
                joinedload(MeetingSegment.session),
            )
            .where(MeetingSegment.review_status == "sent")
            .order_by(MeetingSegment.sent_at.desc())
        ).unique().all()

        total = len(rows)
        page = rows[offset : offset + limit]

        deliveries: list[dict[str, Any]] = []
        for segment in page:
            summary_preview = ""
            summary_type = None
            if segment.approved_summary_json:
                try:
                    payload = json.loads(segment.approved_summary_json)
                    summary_preview = str(payload.get("summary", ""))[:200]
                    summary_type = payload.get("summary_type")
                except json.JSONDecodeError:
                    pass

            deliveries.append(
                {
                    "segment_id": segment.id,
                    "session_id": segment.session_id,
                    "session_title": segment.session.title if segment.session else "",
                    "seq": segment.seq,
                    "job_id": segment.job_id,
                    "summary_type": summary_type,
                    "summary_preview": summary_preview,
                    "sent_at": segment.sent_at,
                    "review_notes": segment.review_notes,
                }
            )

        return {"total": total, "limit": limit, "offset": offset, "deliveries": deliveries}


def get_user_delivery(segment_id: str) -> dict[str, Any] | None:
    with get_db() as db:
        segment = db.scalar(
            select(MeetingSegment)
            .options(
                joinedload(MeetingSegment.job).joinedload(Job.artifacts),
                joinedload(MeetingSegment.session),
            )
            .where(MeetingSegment.id == segment_id)
        )
        if not segment or segment.review_status != "sent":
            return None

        job = get_job(segment.job_id)
        if not job:
            return None

        try:
            payload = json.loads(segment.approved_summary_json or "{}")
        except json.JSONDecodeError:
            payload = {}

        return {
            "segment_id": segment.id,
            "session_id": segment.session_id,
            "session_title": segment.session.title if segment.session else "",
            "seq": segment.seq,
            "sent_at": segment.sent_at,
            "review_notes": segment.review_notes,
            "job_id": segment.job_id,
            "delivery": payload,
            "job": job,
        }
