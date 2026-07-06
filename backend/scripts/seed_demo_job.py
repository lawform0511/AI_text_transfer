"""손상된 jobs.db 삭제 후 데모 작업 1건을 넣습니다.

사용 전:
  - Cursor/VS Code에서 jobs.db 탭을 닫으세요 (텍스트로 열면 DB가 깨집니다).
  - 백엔드(uvicorn)를 잠시 중지하세요.

실행:
  cd backend
  .venv\\Scripts\\python scripts/seed_demo_job.py
"""
from pathlib import Path
import os
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from app.db import init_db
from app.services.job_store import (
    create_job,
    save_job_dialogue,
    save_job_summary,
    save_job_transcript,
)

DB_PATH = BASE / "storage" / "jobs.db"


def remove_db_files() -> None:
    for suffix in ("", "-wal", "-shm", "-journal"):
        path = BASE / "storage" / f"jobs.db{suffix}"
        if path.exists():
            os.remove(path)
            print(f"removed {path}")


def main() -> None:
    try:
        remove_db_files()
    except OSError as error:
        print(
            "jobs.db를 삭제할 수 없습니다. jobs.db 탭을 닫고 백엔드를 중지한 뒤 다시 실행하세요.\n"
            f"  {error}"
        )
        sys.exit(1)

    init_db()

    job = create_job(
        original_filename="team_meeting_sample.mp3",
        saved_filename="demo.mp3",
        saved_path="storage/uploads/demo.mp3",
        file_extension=".mp3",
        content_type="audio/mpeg",
        size=5_242_880,
        source_type="file_upload",
    )
    job_id = job["job_id"]

    transcript = (
        "오늘 회의에서는 신규 기능 일정과 QA 범위를 논의했습니다.\n"
        "다음 주까지 API 문서를 정리하고, 프론트는 작업 이력 페이지를 먼저 배포하기로 했습니다.\n"
        "백엔드는 SQLite 연동 테스트를 마무리하고 배포 준비를 진행합니다."
    )
    dialogue = (
        "화자 1: 이번 스프린트 목표부터 정리할게요.\n"
        "화자 2: 작업 이력 페이지는 이번 주에 올릴 수 있을 것 같아요.\n"
        "화자 1: QA는 핵심 플로우 위주로 진행하죠.\n"
        "화자 2: 문서 다운로드는 DOCX부터 확인하면 됩니다."
    )

    save_job_transcript(job_id, transcript)
    save_job_dialogue(job_id, dialogue)
    save_job_summary(
        job_id,
        summary_type="meeting",
        summary=(
            "팀은 신규 기능 일정과 QA 범위를 확정했으며, API 문서 정리·작업 이력 페이지 배포·"
            "SQLite 연동 마무리를 다음 주까지 진행하기로 했다."
        ),
        decisions=[
            "작업 이력 페이지를 이번 주 우선 배포",
            "QA는 핵심 플로우 위주 진행",
        ],
        tasks=[
            "API 문서 정리",
            "SQLite 연동 테스트 마무리",
            "DOCX 다운로드 검증",
        ],
        assignees=["프론트: 작업 이력 UI", "백엔드: DB·API"],
        summary_model="gpt-4o-mini",
    )

    print(f"seeded demo job: {job_id}")
    print(f"detail URL: http://localhost:3000/jobs/{job_id}")


if __name__ == "__main__":
    main()
