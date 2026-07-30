from datetime import datetime
import json
from pathlib import Path
from typing import Any
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import joinedload

from app.db.models import Job, JobArtifact, MeetingSegment
from app.db.session import get_db

JobStatus = str

BASE_DIR = Path(__file__).resolve().parents[2]
TRANSCRIPT_DIR = BASE_DIR / "storage" / "transcripts"
SUMMARY_DIR = BASE_DIR / "storage" / "summaries"

ALLOWED_STATUSES = {
    "uploaded",
    "transcribing",
    "transcribed",
    "summarizing",
    "completed",
    "failed",
}

SOURCE_TYPES = {
    "file_upload",
    "browser_record",
    "video_upload",
    "document_upload",
    "batch_upload",
}


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _artifact_map(artifacts: list[JobArtifact]) -> dict[str, JobArtifact]:
    return {artifact.artifact_kind: artifact for artifact in artifacts}


def job_to_dict(job: Job) -> dict[str, Any]:
    """DB Job + artifacts → 기존 API/프론트 호환 dict."""
    kinds = _artifact_map(job.artifacts)

    audio = kinds.get("original_audio")
    extracted = kinds.get("extracted_audio")
    transcript_a = kinds.get("transcript")
    dialogue_a = kinds.get("dialogue")
    summary_a = kinds.get("summary")
    approved_a = kinds.get("approved_delivery")

    summary_data: dict[str, Any] = {}
    if summary_a and summary_a.content_json:
        try:
            summary_data = json.loads(summary_a.content_json)
        except json.JSONDecodeError:
            summary_data = {}

    approved_data: dict[str, Any] = {}
    if approved_a and approved_a.content_json:
        try:
            approved_data = json.loads(approved_a.content_json)
        except json.JSONDecodeError:
            approved_data = {}

    input_documents_data: dict[str, Any] = {}
    input_documents_a = kinds.get("input_documents")
    if input_documents_a and input_documents_a.content_json:
        try:
            input_documents_data = json.loads(input_documents_a.content_json)
        except json.JSONDecodeError:
            input_documents_data = {}

    saved_path = audio.storage_path if audio else None
    saved_filename = Path(saved_path).name if saved_path else None
    file_extension = Path(job.original_filename or "").suffix.lower() or None
    content_type = audio.mime_type if audio else None
    size = audio.size_bytes if audio else 0

    if job.source_type in {"document_upload", "batch_upload"} and input_documents_data.get("files"):
        first_file = input_documents_data["files"][0]
        saved_path = first_file.get("storage_path")
        saved_filename = Path(saved_path).name if saved_path else None
        file_extension = first_file.get("extension")
        content_type = first_file.get("content_type")
        size = input_documents_data.get("total_size_bytes") or 0

    return {
        "job_id": job.id,
        "source_type": job.source_type,
        "status": job.status,
        "original_filename": job.original_filename,
        "saved_filename": saved_filename,
        "saved_path": saved_path,
        "file_extension": file_extension,
        "content_type": content_type,
        "size": size,
        "input_documents": input_documents_data or None,
        "extracted_audio_path": extracted.storage_path if extracted else None,
        "recording_duration_sec": job.recording_duration_sec,
        "created_at": job.created_at,
        "updated_at": job.updated_at,
        "error_message": job.error_message,
        "transcript": transcript_a.content_text if transcript_a else None,
        "transcript_path": transcript_a.storage_path if transcript_a else None,
        "transcript_completed_at": job.transcript_completed_at,
        "dialogue": dialogue_a.content_text if dialogue_a else None,
        "dialogue_path": dialogue_a.storage_path if dialogue_a else None,
        "summary_type": job.summary_type,
        "summary": summary_data.get("summary"),
        "decisions": summary_data.get("decisions", []),
        "tasks": summary_data.get("tasks", []),
        "assignees": summary_data.get("assignees", []),
        "legal_scenario": summary_data.get("legal_scenario"),
        "summary_path": summary_a.storage_path if summary_a else None,
        "summary_completed_at": job.summary_completed_at,
        "summary_model": job.summary_model,
        "approved_delivery": approved_data or None,
        "delivered_at": approved_a.created_at if approved_a else None,
    }


def job_to_list_item(job: Job) -> dict[str, Any]:
    """목록 API용 경량 dict."""
    return {
        "job_id": job.id,
        "source_type": job.source_type,
        "status": job.status,
        "original_filename": job.original_filename,
        "summary_type": job.summary_type,
        "recording_duration_sec": job.recording_duration_sec,
        "created_at": job.created_at,
        "updated_at": job.updated_at,
    }


def _upsert_artifact(
    session,
    job: Job,
    *,
    artifact_kind: str,
    storage_path: str | None = None,
    content_text: str | None = None,
    content_json: str | None = None,
    mime_type: str | None = None,
    size_bytes: int | None = None,
) -> JobArtifact:
    now = _now_iso()
    artifact = next((a for a in job.artifacts if a.artifact_kind == artifact_kind), None)

    if artifact is None:
        artifact = JobArtifact(
            job_id=job.id,
            artifact_kind=artifact_kind,
            created_at=now,
            updated_at=now,
        )
        job.artifacts.append(artifact)
        session.add(artifact)
    else:
        artifact.updated_at = now

    if storage_path is not None:
        artifact.storage_path = storage_path
    if content_text is not None:
        artifact.content_text = content_text
    if content_json is not None:
        artifact.content_json = content_json
    if mime_type is not None:
        artifact.mime_type = mime_type
    if size_bytes is not None:
        artifact.size_bytes = size_bytes

    return artifact


def _fetch_job(session, job_id: str) -> Job | None:
    return session.scalar(
        select(Job)
        .options(joinedload(Job.artifacts))
        .where(Job.id == job_id)
    )


def create_job(
    *,
    original_filename: str,
    saved_filename: str,
    saved_path: str,
    file_extension: str,
    content_type: str | None,
    size: int,
    source_type: str = "file_upload",
    recording_duration_sec: int | None = None,
) -> dict[str, Any]:
    if source_type not in SOURCE_TYPES:
        raise ValueError(f"Unsupported source_type: {source_type}")

    job_id = uuid4().hex
    now = _now_iso()

    with get_db() as session:
        job = Job(
            id=job_id,
            source_type=source_type,
            status="uploaded",
            original_filename=original_filename,
            recording_duration_sec=recording_duration_sec,
            created_at=now,
            updated_at=now,
        )
        session.add(job)
        session.flush()

        _upsert_artifact(
            session,
            job,
            artifact_kind="original_audio",
            storage_path=saved_path,
            mime_type=content_type,
            size_bytes=size,
        )
        session.refresh(job, attribute_names=["artifacts"])

        return job_to_dict(job)


def _format_input_files_job_title(files: list[dict[str, Any]]) -> str:
    if not files:
        return "파일 묶음"

    first_name = str(files[0].get("original_filename", "파일")).strip()
    if len(files) == 1:
        return first_name
    return f"{first_name} 외 {len(files) - 1}건"


def create_input_files_job(
    *,
    files: list[dict[str, Any]],
    source_type: str,
    job_id: str | None = None,
) -> dict[str, Any]:
    """PDF·DOCX·음성·영상 다중/혼합 업로드 Job 생성."""
    if not files:
        raise ValueError("업로드할 파일이 없습니다.")
    if source_type not in SOURCE_TYPES:
        raise ValueError(f"Unsupported source_type: {source_type}")

    resolved_job_id = job_id or uuid4().hex
    now = _now_iso()
    total_size = sum(int(file_entry.get("size_bytes") or 0) for file_entry in files)

    manifest = {
        "file_count": len(files),
        "total_size_bytes": total_size,
        "files": files,
    }
    manifest_json = json.dumps(manifest, ensure_ascii=False)

    with get_db() as session:
        job = Job(
            id=resolved_job_id,
            source_type=source_type,
            status="uploaded",
            original_filename=_format_input_files_job_title(files),
            created_at=now,
            updated_at=now,
        )
        session.add(job)
        session.flush()

        _upsert_artifact(
            session,
            job,
            artifact_kind="input_documents",
            content_json=manifest_json,
            mime_type="application/json",
            size_bytes=total_size,
        )
        session.refresh(job, attribute_names=["artifacts"])

        return job_to_dict(job)


def create_document_job(
    *,
    files: list[dict[str, Any]],
    job_id: str | None = None,
) -> dict[str, Any]:
    return create_input_files_job(
        files=files,
        source_type="document_upload",
        job_id=job_id,
    )


def create_batch_job(
    *,
    files: list[dict[str, Any]],
    job_id: str | None = None,
) -> dict[str, Any]:
    return create_input_files_job(
        files=files,
        source_type="batch_upload",
        job_id=job_id,
    )


def save_job_extracted_audio(job_id: str, storage_path: str) -> dict[str, Any] | None:
    """영상에서 추출한 mp3를 job_artifacts(extracted_audio)에 저장한다."""
    path = Path(storage_path)
    size = path.stat().st_size if path.exists() else None

    with get_db() as session:
        job = _fetch_job(session, job_id)
        if not job:
            return None

        job.updated_at = _now_iso()

        _upsert_artifact(
            session,
            job,
            artifact_kind="extracted_audio",
            storage_path=storage_path,
            mime_type="audio/mpeg",
            size_bytes=size,
        )

        session.refresh(job, attribute_names=["artifacts"])
        return job_to_dict(job)


def _overlay_approved_delivery(data: dict[str, Any]) -> dict[str, Any]:
    approved = data.get("approved_delivery") or {}
    if not approved:
        return data

    data["summary_type"] = approved.get("summary_type") or data.get("summary_type")
    data["summary"] = approved.get("summary")
    data["decisions"] = approved.get("decisions") or []
    data["tasks"] = approved.get("tasks") or []
    data["assignees"] = approved.get("assignees") or []
    data["legal_scenario"] = approved.get("legal_scenario")
    data["is_delivered"] = True
    data["delivery_status"] = "sent"
    return data


def _mask_pending_delivery(data: dict[str, Any], review_status: str) -> dict[str, Any]:
    data["delivery_status"] = review_status
    data["delivery_blocked"] = True
    data["is_delivered"] = False
    data["summary"] = None
    data["decisions"] = []
    data["tasks"] = []
    data["assignees"] = []
    data["legal_scenario"] = None
    return data


def _apply_segment_delivery_policy(data: dict[str, Any], job_id: str) -> dict[str, Any]:
    with get_db() as session:
        segment = session.scalar(select(MeetingSegment).where(MeetingSegment.job_id == job_id))
        if not segment:
            return data

        data["segment_id"] = segment.id
        data["segment_review_status"] = segment.review_status

        if segment.review_status == "sent":
            data["segment_id"] = segment.id
            return _overlay_approved_delivery(data)

        if data.get("summary") or data.get("legal_scenario"):
            return _mask_pending_delivery(data, segment.review_status)

        return data


def get_job(job_id: str) -> dict[str, Any] | None:
    with get_db() as session:
        job = _fetch_job(session, job_id)
        if job:
            data = job_to_dict(job)
            return _apply_segment_delivery_policy(data, job_id)

    loaded = load_job_from_disk(job_id)
    if loaded:
        return _apply_segment_delivery_policy(loaded, job_id)
    return None


def list_jobs(
    *,
    source_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    with get_db() as session:
        count_query = select(func.count()).select_from(Job)
        query = select(Job).order_by(Job.created_at.desc())

        if source_type:
            if source_type not in SOURCE_TYPES:
                raise ValueError(f"Unsupported source_type: {source_type}")
            count_query = count_query.where(Job.source_type == source_type)
            query = query.where(Job.source_type == source_type)

        total = session.scalar(count_query) or 0
        jobs = session.scalars(query.offset(offset).limit(limit)).all()

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "jobs": [job_to_list_item(job) for job in jobs],
        }


def load_job_from_disk(job_id: str) -> dict[str, Any] | None:
    """파일만 남아 있을 때 job 복원. 복원 성공 시 DB에도 저장한다."""
    transcript_path = TRANSCRIPT_DIR / f"{job_id}.txt"

    if not transcript_path.exists():
        return None

    transcript = transcript_path.read_text(encoding="utf-8")

    dialogue_path = TRANSCRIPT_DIR / f"{job_id}_dialogue.txt"
    dialogue = dialogue_path.read_text(encoding="utf-8") if dialogue_path.exists() else None

    summary_path = SUMMARY_DIR / f"{job_id}.json"
    summary_data: dict[str, Any] = {}
    if summary_path.exists():
        try:
            summary_data = json.loads(summary_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            summary_data = {}

    now = _now_iso()
    source_type = "file_upload"
    original_filename = summary_data.get("original_filename") or "restored.txt"

    # uploads 폴더에서 job_id가 포함된 파일 탐색 (없으면 None)
    uploads_dir = BASE_DIR / "storage" / "uploads"
    saved_path = None
    saved_filename = None
    size = 0
    content_type = None
    if uploads_dir.exists():
        for candidate in uploads_dir.iterdir():
            if job_id in candidate.stem or candidate.stem == job_id:
                saved_path = str(candidate)
                saved_filename = candidate.name
                size = candidate.stat().st_size
                break

    with get_db() as session:
        existing = _fetch_job(session, job_id)
        if existing:
            return job_to_dict(existing)

        job = Job(
            id=job_id,
            source_type=source_type,
            status="completed" if summary_data else "transcribed",
            original_filename=original_filename,
            summary_type=summary_data.get("summary_type"),
            summary_model=summary_data.get("model"),
            summary_completed_at=summary_data.get("created_at"),
            created_at=summary_data.get("created_at", now),
            updated_at=now,
        )
        session.add(job)
        session.flush()

        if saved_path:
            _upsert_artifact(
                session,
                job,
                artifact_kind="original_audio",
                storage_path=saved_path,
                mime_type=content_type,
                size_bytes=size,
            )

        _upsert_artifact(
            session,
            job,
            artifact_kind="transcript",
            storage_path=str(transcript_path),
            content_text=transcript,
        )

        if dialogue:
            _upsert_artifact(
                session,
                job,
                artifact_kind="dialogue",
                storage_path=str(dialogue_path),
                content_text=dialogue,
            )

        if summary_data:
            _upsert_artifact(
                session,
                job,
                artifact_kind="summary",
                storage_path=str(summary_path) if summary_path.exists() else None,
                content_json=json.dumps(summary_data, ensure_ascii=False),
            )

        session.refresh(job, attribute_names=["artifacts"])
        return job_to_dict(job)


def update_job_status(
    job_id: str,
    status: JobStatus,
    *,
    error_message: str | None = None,
) -> dict[str, Any] | None:
    if status not in ALLOWED_STATUSES:
        raise ValueError(f"Unsupported job status: {status}")

    with get_db() as session:
        job = _fetch_job(session, job_id)
        if not job:
            return None

        job.status = status
        job.updated_at = _now_iso()
        job.error_message = error_message

        session.refresh(job, attribute_names=["artifacts"])
        return job_to_dict(job)


def save_job_transcript(job_id: str, transcript: str) -> dict[str, Any] | None:
    with get_db() as session:
        job = _fetch_job(session, job_id)
        if not job:
            return None

        now = _now_iso()
        TRANSCRIPT_DIR.mkdir(parents=True, exist_ok=True)
        transcript_path = TRANSCRIPT_DIR / f"{job_id}.txt"
        transcript_path.write_text(transcript, encoding="utf-8", newline="\n")

        job.status = "transcribed"
        job.transcript_completed_at = now
        job.updated_at = now
        job.error_message = None

        _upsert_artifact(
            session,
            job,
            artifact_kind="transcript",
            storage_path=str(transcript_path),
            content_text=transcript,
        )

        session.flush()
        session.expire(job, ["artifacts"])
        refreshed_job = _fetch_job(session, job_id)
        return job_to_dict(refreshed_job) if refreshed_job else None


def save_job_dialogue(job_id: str, dialogue: str) -> dict[str, Any] | None:
    with get_db() as session:
        job = _fetch_job(session, job_id)
        if not job:
            return None

        TRANSCRIPT_DIR.mkdir(parents=True, exist_ok=True)
        dialogue_path = TRANSCRIPT_DIR / f"{job_id}_dialogue.txt"
        dialogue_path.write_text(dialogue, encoding="utf-8", newline="\n")

        job.updated_at = _now_iso()

        _upsert_artifact(
            session,
            job,
            artifact_kind="dialogue",
            storage_path=str(dialogue_path),
            content_text=dialogue,
        )

        session.refresh(job, attribute_names=["artifacts"])
        return job_to_dict(job)


def save_job_summary(
    job_id: str,
    *,
    summary_type: str,
    summary: str,
    decisions: list[str],
    tasks: list[str],
    assignees: list[str],
    summary_model: str,
    legal_scenario: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    with get_db() as session:
        job = _fetch_job(session, job_id)
        if not job:
            return None

        now = _now_iso()
        SUMMARY_DIR.mkdir(parents=True, exist_ok=True)
        summary_path = SUMMARY_DIR / f"{job_id}.json"

        summary_payload: dict[str, Any] = {
            "summary_type": summary_type,
            "summary": summary,
            "decisions": decisions,
            "tasks": tasks,
            "assignees": assignees,
            "model": summary_model,
            "created_at": now,
        }
        if legal_scenario is not None:
            summary_payload["legal_scenario"] = legal_scenario
        summary_json = json.dumps(summary_payload, ensure_ascii=False, indent=2)
        summary_path.write_text(summary_json, encoding="utf-8")

        job.status = "completed"
        job.summary_type = summary_type
        job.summary_model = summary_model
        job.summary_completed_at = now
        job.updated_at = now
        job.error_message = None

        _upsert_artifact(
            session,
            job,
            artifact_kind="summary",
            storage_path=str(summary_path),
            content_json=summary_json,
            mime_type="application/json",
        )

        session.refresh(job, attribute_names=["artifacts"])
        return job_to_dict(job)


def save_job_approved_delivery(
    job_id: str,
    *,
    delivery_payload: dict[str, Any],
    sent_at: str,
) -> dict[str, Any] | None:
    with get_db() as session:
        job = _fetch_job(session, job_id)
        if not job:
            return None

        payload = {
            **delivery_payload,
            "sent_at": sent_at,
        }
        content_json = json.dumps(payload, ensure_ascii=False, indent=2)

        _upsert_artifact(
            session,
            job,
            artifact_kind="approved_delivery",
            content_json=content_json,
            mime_type="application/json",
        )
        job.updated_at = sent_at
        session.refresh(job, attribute_names=["artifacts"])
        return job_to_dict(job)
