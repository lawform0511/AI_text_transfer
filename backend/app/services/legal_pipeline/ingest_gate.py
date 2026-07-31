"""Stage 0 — 자료 인제스트 품질 게이트 (LLM 미사용)."""

from __future__ import annotations

import os
import re


def _min_chars() -> int:
    raw = os.getenv("LEGAL_MIN_SOURCE_CHARS", "200").strip()
    try:
        return max(50, int(raw))
    except ValueError:
        return 200


def assess_source_text(text: str) -> dict[str, object]:
    """추출 텍스트 품질 지표. 게이트 통과 여부·경고를 반환한다."""
    stripped = (text or "").strip()
    hangul = len(re.findall(r"[가-힣]", stripped))
    ocr_tags = len(re.findall(r"\[OCR(?:-AI)?\]", stripped, flags=re.IGNORECASE))
    hangul_ratio = (hangul / len(stripped)) if stripped else 0.0

    warnings: list[str] = []
    if ocr_tags >= 3:
        warnings.append(
            "OCR 태그가 다수입니다. 카톡·스크린샷 캡처는 발화 순서가 뒤섞일 수 있으니 "
            "원본 이미지와 대조하세요."
        )
    if stripped and hangul_ratio < 0.15:
        warnings.append(
            "한글 비율이 낮습니다. 추출 실패·깨진 OCR 가능성이 있습니다."
        )

    return {
        "char_count": len(stripped),
        "hangul_count": hangul,
        "hangul_ratio": round(hangul_ratio, 3),
        "ocr_tag_count": ocr_tags,
        "warnings": warnings,
        "min_chars": _min_chars(),
    }


def gate_source_text(text: str) -> dict[str, object]:
    """추출 결과가 너무 짧으면 파이프라인을 중단한다."""
    meta = assess_source_text(text)
    min_chars = int(meta["min_chars"])
    char_count = int(meta["char_count"])

    if char_count < min_chars:
        raise ValueError(
            f"추출 텍스트가 {char_count}자로 부족합니다(최소 {min_chars}자). "
            "이미지 PDF·OCR 실패로 빈 자료를 보고서에 넣지 않습니다. "
            "텍스트 PDF·DOCX·녹취 전사본을 사용하거나 OCR을 다시 시도하세요."
        )

    return meta
