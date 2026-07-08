"""검수 상태 전이 규칙 (Phase D)."""

REVIEW_STATUSES = {"pending", "in_review", "approved", "sent"}

REVIEW_STATUS_LABELS = {
    "pending": "검수 대기",
    "in_review": "검수 중",
    "approved": "승인",
    "sent": "발송 완료",
}

REVIEW_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"in_review", "approved"},
    "in_review": {"pending", "approved"},
    "approved": {"in_review", "sent"},
    "sent": set(),
}


def validate_review_transition(current: str, target: str) -> None:
    if current not in REVIEW_STATUSES or target not in REVIEW_STATUSES:
        raise ValueError("Invalid review status.")
    allowed = REVIEW_TRANSITIONS.get(current, set())
    if target not in allowed:
        raise ValueError(
            f"'{REVIEW_STATUS_LABELS.get(current, current)}'에서 "
            f"'{REVIEW_STATUS_LABELS.get(target, target)}'(으)로 변경할 수 없습니다."
        )
