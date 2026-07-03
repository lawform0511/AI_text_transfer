from datetime import datetime
import json
from pathlib import Path
from typing import Any
from uuid import uuid4

JobStatus = str

BASE_DIR = Path(__file__).resolve().parents[2]
TRANSCRIPT_DIR = BASE_DIR / "storage" / "transcripts"
SUMMARY_DIR = BASE_DIR / "storage" / "summaries"

ALLOWED_STATUSES = {
    "uploaded",
    "transcribing",
    "transcribed",
    "summarizing",
    "generating_documents",
    "completed",
    "failed",
}

JOB_STORE: dict[str, dict[str, Any]] = {}


def create_job(
    *,
    original_filename: str,
    saved_filename: str,
    saved_path: str,
    file_extension: str,
    content_type: str | None,
    size: int,
) -> dict[str, Any]:
    job_id = uuid4().hex
    now = datetime.now().isoformat(timespec="seconds")

    job = {
        "job_id": job_id,
        "status": "uploaded",
        "original_filename": original_filename,
        "saved_filename": saved_filename,
        "saved_path": saved_path,
        "file_extension": file_extension,
        "content_type": content_type,
        "size": size,
        "created_at": now,
        "updated_at": now,
        "error_message": None,
        "transcript": None,
        "transcript_path": None,
        "transcript_completed_at": None,
        "dialogue": None,
        "dialogue_path": None,
        "summary_type": None,
        "summary": None,
        "decisions": [],
        "tasks": [],
        "assignees": [],
        "summary_path": None,
        "summary_completed_at": None,
        "summary_model": None,
    }

    JOB_STORE[job_id] = job
    return job


def get_job(job_id: str) -> dict[str, Any] | None:
    return JOB_STORE.get(job_id)


def load_job_from_disk(job_id: str) -> dict[str, Any] | None:
    """메모리에 job이 없을 때(예: 서버 재시작) 저장된 파일로 job을 복원한다.

    DB 없이도 이미 저장해둔 transcript / dialogue / summary 파일을 읽어
    다운로드 등 후속 작업이 가능하도록 한다.
    """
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

    now = datetime.now().isoformat(timespec="seconds")

    job = {
        "job_id": job_id,
        "status": "completed" if summary_data else "transcribed",
        "original_filename": None,
        "saved_filename": None,
        "saved_path": None,
        "file_extension": None,
        "content_type": None,
        "size": 0,
        "created_at": summary_data.get("created_at", now),
        "updated_at": now,
        "error_message": None,
        "transcript": transcript,
        "transcript_path": str(transcript_path),
        "transcript_completed_at": None,
        "dialogue": dialogue,
        "dialogue_path": str(dialogue_path) if dialogue else None,
        "summary_type": summary_data.get("summary_type"),
        "summary": summary_data.get("summary"),
        "decisions": summary_data.get("decisions", []),
        "tasks": summary_data.get("tasks", []),
        "assignees": summary_data.get("assignees", []),
        "summary_path": str(summary_path) if summary_path.exists() else None,
        "summary_completed_at": summary_data.get("created_at"),
        "summary_model": summary_data.get("model"),
    }

    JOB_STORE[job_id] = job
    return job


def update_job_status(
    job_id: str,
    status: JobStatus,
    *,
    error_message: str | None = None,
) -> dict[str, Any] | None:
    if status not in ALLOWED_STATUSES:
        raise ValueError(f"Unsupported job status: {status}")

    job = JOB_STORE.get(job_id)

    if not job:
        return None

    job["status"] = status
    job["updated_at"] = datetime.now().isoformat(timespec="seconds")
    job["error_message"] = error_message

    return job


def save_job_transcript(job_id: str, transcript: str) -> dict[str, Any] | None:
    job = JOB_STORE.get(job_id)

    if not job:
        return None

    now = datetime.now().isoformat(timespec="seconds")

    TRANSCRIPT_DIR.mkdir(parents=True, exist_ok=True)
    transcript_path = TRANSCRIPT_DIR / f"{job_id}.txt"

    with transcript_path.open("w", encoding="utf-8", newline="\n") as file:
        file.write(transcript)

    job["status"] = "transcribed"
    job["transcript"] = transcript
    job["transcript_path"] = str(transcript_path)
    job["transcript_completed_at"] = now
    job["updated_at"] = now
    job["error_message"] = None

    return job


def save_job_dialogue(job_id: str, dialogue: str) -> dict[str, Any] | None:
    job = JOB_STORE.get(job_id)

    if not job:
        return None

    TRANSCRIPT_DIR.mkdir(parents=True, exist_ok=True)
    dialogue_path = TRANSCRIPT_DIR / f"{job_id}_dialogue.txt"

    with dialogue_path.open("w", encoding="utf-8", newline="\n") as file:
        file.write(dialogue)

    job["dialogue"] = dialogue
    job["dialogue_path"] = str(dialogue_path)
    job["updated_at"] = datetime.now().isoformat(timespec="seconds")

    return job


def save_job_summary(
    job_id: str,
    *,
    summary_type: str,
    summary: str,
    decisions: list[str],
    tasks: list[str],
    assignees: list[str],
    summary_model: str,
) -> dict[str, Any] | None:
    job = JOB_STORE.get(job_id)

    if not job:
        return None

    now = datetime.now().isoformat(timespec="seconds")

    SUMMARY_DIR.mkdir(parents=True, exist_ok=True)
    summary_path = SUMMARY_DIR / f"{job_id}.json"

    summary_payload = {
        "summary_type": summary_type,
        "summary": summary,
        "decisions": decisions,
        "tasks": tasks,
        "assignees": assignees,
        "model": summary_model,
        "created_at": now,
    }

    summary_path.write_text(
        json.dumps(summary_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    job["status"] = "completed"
    job["summary_type"] = summary_type
    job["summary"] = summary
    job["decisions"] = decisions
    job["tasks"] = tasks
    job["assignees"] = assignees
    job["summary_path"] = str(summary_path)
    job["summary_completed_at"] = now
    job["summary_model"] = summary_model
    job["updated_at"] = now
    job["error_message"] = None

    return job
