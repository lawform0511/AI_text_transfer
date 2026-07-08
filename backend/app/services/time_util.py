"""앱 전역 시각 — UTC ISO(Z) 저장, 프론트에서 KST 표시."""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

KST = ZoneInfo("Asia/Seoul")


def now_iso() -> str:
    """예: 2026-07-08T07:36:23Z"""
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def now_kst_label() -> str:
    """세션 제목 등: MM-DD HH:mm (한국 시간)"""
    local = datetime.now(KST).replace(microsecond=0)
    return local.strftime("%m-%d %H:%M")
