"""법률 보고서 5단계 오케스트레이션."""

from __future__ import annotations

import os
import time
from typing import Any

from app.services.legal_case_report_mapper import normalize_case_report
from app.services.legal_pipeline.content_service import build_content
from app.services.legal_pipeline.density_enrich import enrich_case_report
from app.services.legal_pipeline.ingest_gate import gate_source_text
from app.services.legal_pipeline.law_service import build_law_json
from app.services.legal_pipeline.ledger_service import extract_ledger
from app.services.legal_pipeline.llm_util import get_legal_model
from app.services.legal_pipeline.validate import format_errors, validate_case_report

# Stage 사이 대기. 기본 0(품질 무관). 429(TPM)가 잦으면 2~12로 올린다.
# 재시도·백오프는 openai_client.post_json에 이미 있다.
_STAGE_PAUSE_SEC = float(os.getenv("LEGAL_STAGE_PAUSE_SEC", "0") or "0")


def _strict_mode() -> bool:
    return os.getenv("LEGAL_REPORT_STRICT", "").strip().lower() in {"1", "true", "yes"}


def _pause_between_stages() -> None:
    if _STAGE_PAUSE_SEC > 0:
        time.sleep(_STAGE_PAUSE_SEC)


def _derive_from_ledger(ledger: dict[str, Any]) -> dict[str, Any]:
    """UI 호환용 confirmed_facts / timeline / participants."""
    facts = []
    for quote in (ledger.get("quotes") or [])[:30]:
        facts.append(
            {
                "statement": f"[{quote.get('id')}] {quote.get('화자')}: {quote.get('성질')}",
                "evidence_quote": quote.get("원문") or "",
            }
        )

    timeline = []
    for idx, row in enumerate(ledger.get("timeline") or [], start=1):
        timeline.append(
            {
                "sequence": str(idx),
                "date_or_period": row.get("일시") or "",
                "description": row.get("사건") or "",
                "evidence_quote": "",
                "certainty": "alleged",
            }
        )

    participants = []
    for party in ledger.get("parties") or []:
        participants.append(
            {
                "role": party.get("역할추정") or "역할 미확인",
                "name_or_description": party.get("표기") or "(공란 — 명칭 불명)",
            }
        )

    return {
        "confirmed_facts": facts,
        "factual_timeline": timeline,
        "participants": participants,
    }


def run_legal_report_pipeline(
    transcript: str,
    *,
    input_mode: str = "transcript",
) -> dict[str, Any]:
    if not (transcript or "").strip():
        raise ValueError("Transcript is empty.")

    # legal_scenario_service와 순환 import 방지
    from app.services.legal_scenario_service import (
        LEGAL_DISCLAIMER_DOCUMENT,
        LEGAL_DISCLAIMER_TRANSCRIPT,
        _normalize_dispute_intake,
    )

    # Stage 0
    ingest_meta = gate_source_text(transcript)

    # Stage 1
    ledger = extract_ledger(transcript)
    _pause_between_stages()

    # Stage 2
    law = build_law_json(ledger)
    _pause_between_stages()

    # Stage 3 (+ enrich + optional retry after Stage 4 fail)
    content = build_content(ledger, law)
    case_report_raw = content.get("case_report")
    if not isinstance(case_report_raw, dict):
        case_report_raw = {}
    case_report_raw = enrich_case_report(case_report_raw, ledger=ledger, law=law)
    content["case_report"] = case_report_raw
    validation_errors = validate_case_report(case_report_raw, full_payload=content)

    retried = False
    if validation_errors:
        retried = True
        _pause_between_stages()
        content = build_content(
            ledger,
            law,
            validation_feedback=format_errors(validation_errors),
        )
        case_report_raw = content.get("case_report")
        if not isinstance(case_report_raw, dict):
            case_report_raw = {}
        case_report_raw = enrich_case_report(case_report_raw, ledger=ledger, law=law)
        content["case_report"] = case_report_raw
        validation_errors = validate_case_report(case_report_raw, full_payload=content)

    if validation_errors and _strict_mode():
        raise RuntimeError(
            "법률 보고서 검증 실패(LEGAL_REPORT_STRICT):\n"
            + format_errors(validation_errors)
        )

    disclaimer = (
        LEGAL_DISCLAIMER_DOCUMENT
        if input_mode == "document"
        else LEGAL_DISCLAIMER_TRANSCRIPT
    )

    header = {
        "matter_title": "",
        "consultation_type": "분쟁 자료·증거 묶음" if input_mode == "document" else "법률 상담",
        "recorded_at_hint": "",
    }
    dispute_intake = _normalize_dispute_intake(content.get("dispute_intake"), header)
    if dispute_intake.get("matter_title"):
        header["matter_title"] = dispute_intake["matter_title"]

    derived = _derive_from_ledger(ledger)

    accuracy_warnings: list[str] = list(ingest_meta.get("warnings") or [])  # type: ignore[arg-type]
    meta = ledger.get("_meta") or {}
    if meta.get("thin_quotes"):
        accuracy_warnings.append(
            f"사실 원장 인용이 {meta.get('quote_count', 0)}개로 얇습니다. "
            "원문·OCR 품질을 확인하고 ledger를 재검토하세요."
        )
    if validation_errors:
        accuracy_warnings.append(
            "Stage4 검증 일부 실패(재시도 후에도 잔존). DOCX는 생성되나 변호사 검토 필수: "
            + "; ".join(validation_errors[:8])
        )
    accuracy_warnings.append(str(law.get("note") or ""))

    legal_scenario: dict[str, Any] = {
        "disclaimer": disclaimer,
        "dispute_intake": dispute_intake,
        "document_header": header,
        "overview": {
            "topic": dispute_intake.get("dispute_core_cause")
            or dispute_intake.get("matter_title")
            or "",
            "participants": derived["participants"],
            "consultation_context": dispute_intake.get("dispute_start_timing") or "",
        },
        "factual_timeline": derived["factual_timeline"],
        "confirmed_facts": derived["confirmed_facts"],
        "claims_and_positions": [],
        "disputed_or_unverified": [
            {"statement": c.get("설명") or "", "reason": "ledger contradictions"}
            for c in (ledger.get("contradictions") or [])
        ],
        "legal_issues": [
            str(x).strip()
            for x in (content.get("legal_issues") or [])
            if str(x).strip()
        ],
        "scenarios": [],
        "risks_and_cautions": [
            str(x).strip()
            for x in (content.get("risks_and_cautions") or [])
            if str(x).strip()
        ],
        "questions_to_confirm": [],
        "required_documents": [
            d.get("명칭") or ""
            for d in (ledger.get("documents") or [])
            if (d.get("보유여부") or "").find("미확보") >= 0
        ],
        "follow_up_tasks": [
            str(x).strip()
            for x in (content.get("follow_up_tasks") or [])
            if str(x).strip()
        ],
        "accuracy_warnings": [w for w in accuracy_warnings if w],
        "pipeline": {
            "stages": ["ingest", "ledger", "law", "content", "validate"],
            "ingest": ingest_meta,
            "ledger_meta": meta,
            "validation_errors": validation_errors,
            "content_retried": retried,
            "law_source": law.get("source"),
        },
        "ledger": {k: v for k, v in ledger.items() if not k.startswith("_")},
        "law": law,
    }

    executive_summary = str(content.get("executive_summary") or "").strip()
    if not executive_summary:
        executive_summary = (
            f"{dispute_intake.get('matter_title') or '본 사건'}에 대한 "
            "5단계 파이프라인(사실원장→법령→보고서) 초안입니다. "
            "ledger·law·원문을 대조하여 검토하세요."
        )

    legal_scenario["summary"] = executive_summary
    normalized = normalize_case_report(
        content.get("case_report"),
        legal=legal_scenario,
    )
    # mapper 후에도 ledger·law로 한 번 더 밀도 보정
    legal_scenario["case_report"] = enrich_case_report(
        normalized,
        ledger=ledger,
        law=law,
    )

    post_errors = validate_case_report(legal_scenario["case_report"])
    if post_errors:
        legal_scenario["pipeline"]["post_normalize_warnings"] = post_errors[:12]

    model = str(content.get("_model") or get_legal_model())

    return {
        "summary_type": "legal_scenario",
        "summary": executive_summary,
        "decisions": legal_scenario["legal_issues"],
        "tasks": legal_scenario["follow_up_tasks"],
        "assignees": [
            p["name_or_description"]
            for p in legal_scenario["overview"]["participants"]
            if p["name_or_description"] not in {"명칭 미상", "(공란 — 명칭 불명)"}
        ],
        "legal_scenario": legal_scenario,
        "model": model,
    }
