"""백엔드 통합 테스트 (OpenAI·실제 오디오 불필요).

실행:
  cd backend
  .venv\\Scripts\\python scripts/test_integration.py           # 전체
  .venv\\Scripts\\python scripts/test_integration.py --phase bc
  .venv\\Scripts\\python scripts/test_integration.py --phase d
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from app.db import init_db
from app.services.admin_service import (
    get_admin_overview,
    get_admin_segment,
    get_admin_session,
    list_admin_sessions,
    update_segment_review_status,
)
from app.services.delivery_service import (
    get_segment_draft,
    list_user_deliveries,
    save_segment_draft,
    send_segment_delivery,
)
from app.services.job_store import get_job, save_job_summary, save_job_transcript
from app.services.review_workflow import validate_review_transition
from app.services.session_service import (
    add_segment_upload,
    complete_meeting_session,
    create_meeting_session,
    get_meeting_session,
)

UPLOAD_DIR = BASE / "storage" / "uploads"
MINIMAL_LEGAL_SCENARIO = {
    "disclaimer": "test",
    "overview": {"topic": "t", "participants": [], "consultation_context": ""},
    "confirmed_facts": [],
    "legal_issues": [],
    "scenarios": [],
    "risks_and_cautions": [],
    "questions_to_confirm": [],
    "follow_up_tasks": [],
    "accuracy_warnings": [],
}


def ok(label: str) -> None:
    print(f"  OK  {label}")


def fail(label: str, detail: str = "") -> None:
    print(f"  FAIL {label} {detail}")
    raise SystemExit(1)


def write_fake_upload(name: str) -> Path:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    path = UPLOAD_DIR / name
    path.write_bytes(b"fake-audio-bytes-for-test")
    return path


def seed_segment(
    *,
    title: str,
    upload_name: str,
    original_filename: str = "test.webm",
    duration_sec: int = 120,
) -> tuple[str, str, str]:
    session = create_meeting_session(title=title, session_type="legal_meeting")
    session_id = session["session_id"]
    demo_path = write_fake_upload(upload_name)

    result = add_segment_upload(
        session_id,
        original_filename=original_filename,
        saved_filename=demo_path.name,
        saved_path=str(demo_path),
        file_extension=".webm",
        content_type="audio/webm",
        size=len(demo_path.read_bytes()),
        recording_duration_sec=duration_sec,
        end_reason="manual",
        started_at="2026-07-07T10:00:00",
    )
    return session_id, result["segment"]["segment_id"], result["job"]["job_id"]


def seed_job_summary(job_id: str, *, summary: str = "AI 초안 요약") -> None:
    save_job_transcript(job_id, "의뢰인은 계약 해지 통보를 2024년 3월에 받았다고 진술하였다.")
    save_job_summary(
        job_id,
        summary_type="legal_scenario",
        summary=summary,
        decisions=["계약 해지 통보 효력"],
        tasks=["계약서 원본 확보"],
        assignees=["의뢰인"],
        summary_model="test-model",
        legal_scenario={
            **MINIMAL_LEGAL_SCENARIO,
            "disclaimer": "테스트 면책",
            "overview": {"topic": "계약", "participants": [], "consultation_context": "상담"},
            "legal_issues": ["해지 통보"],
        },
    )


def run_phase_bc() -> None:
    print("=== Phase B/C 통합 테스트 ===\n")

    session_id, segment_id, job_id = seed_segment(
        title="테스트 세션",
        upload_name="test_segment.webm",
        original_filename="test_seg1.webm",
    )
    ok(f"세션·구간 생성 {session_id[:8]}… job={job_id[:8]}…")

    seed_job_summary(job_id)
    job = get_job(job_id)
    if not job or not job.get("transcript"):
        fail("job transcript")
    ok("Job 전사·요약 저장")

    complete_meeting_session(session_id)
    refreshed = get_meeting_session(session_id)
    if refreshed["status"] != "completed":
        fail("session complete")
    ok("세션 종료")

    overview = get_admin_overview()
    if overview["segments_total"] < 1:
        fail("admin overview segments")
    ok(f"Admin overview segments={overview['segments_total']}")

    admin_session = get_admin_session(session_id)
    if not admin_session or len(admin_session.get("segments", [])) != 1:
        fail("admin session detail")
    ok("Admin 세션 상세")

    detail = get_admin_segment(segment_id)
    if not detail or detail["segment"]["job_id"] != job_id:
        fail("admin segment detail")
    ok("Admin 구간 상세")

    seg = update_segment_review_status(segment_id, "in_review")
    if seg["review_status"] != "in_review":
        fail("review in_review")
    ok("검수 상태 in_review")

    update_segment_review_status(segment_id, "approved")
    ok("검수 상태 approved")

    filtered = list_admin_sessions(review_status="approved")
    ids = [s["session_id"] for s in filtered["sessions"]]
    if session_id not in ids:
        fail("filter by review_status")
    ok("Admin 필터 (approved)")

    print("\n=== Phase B/C 전체 통과 ===")


def run_phase_d() -> None:
    print("=== Phase D 통합 테스트 ===\n")

    try:
        validate_review_transition("pending", "sent")
        fail("invalid transition should raise")
    except ValueError:
        ok("전이 규칙: pending→sent 차단")

    _, segment_id, job_id = seed_segment(
        title="Phase D 테스트",
        upload_name="test_phase_d.webm",
        original_filename="d.webm",
        duration_sec=60,
    )
    ok("구간·Job 생성")

    seed_job_summary(job_id)
    ok("Job 요약 저장")

    masked = get_job(job_id)
    if masked and masked.get("summary") is not None:
        fail("발송 전 summary 마스킹")
    if not masked or not masked.get("delivery_blocked"):
        fail("delivery_blocked 플래그")
    ok("발송 전 사용자 요약 숨김")

    update_segment_review_status(segment_id, "in_review")
    update_segment_review_status(segment_id, "approved")
    ok("검수 상태 in_review → approved")

    save_segment_draft(
        segment_id,
        draft={
            "summary_type": "legal_scenario",
            "summary": "관제 편집 후 요약",
            "decisions": ["확정 쟁점"],
            "tasks": ["자료 요청"],
            "assignees": ["의뢰인"],
            "legal_scenario": {
                **MINIMAL_LEGAL_SCENARIO,
                "disclaimer": "발송본",
                "overview": {"topic": "편집", "participants": [], "consultation_context": ""},
            },
        },
        review_notes="테스트 검수 완료",
    )
    draft = get_segment_draft(segment_id)
    if draft["draft"]["summary"] != "관제 편집 후 요약":
        fail("draft save")
    ok("검수 초안 저장·조회")

    send_segment_delivery(segment_id)
    ok("발송")

    delivered = get_job(job_id)
    if not delivered or delivered.get("summary") != "관제 편집 후 요약":
        fail("발송 후 approved summary")
    if not delivered.get("is_delivered"):
        fail("is_delivered")
    ok("발송 후 사용자 요약 노출")

    listings = list_user_deliveries()
    if listings["total"] < 1:
        fail("deliveries list")
    ok(f"발송 목록 {listings['total']}건")

    print("\n=== Phase D 전체 통과 ===")


def main() -> None:
    parser = argparse.ArgumentParser(description="백엔드 Phase B/C/D 통합 테스트")
    parser.add_argument(
        "--phase",
        choices=("bc", "d", "all"),
        default="all",
        help="실행할 테스트 (기본: all)",
    )
    args = parser.parse_args()

    init_db()

    if args.phase in ("bc", "all"):
        run_phase_bc()
        if args.phase == "all":
            print()

    if args.phase in ("d", "all"):
        run_phase_d()


if __name__ == "__main__":
    main()
