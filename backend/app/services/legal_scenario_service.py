"""법률 시나리오(추측) 요약 — 전사·문서 근거 분리·분쟁 시나리오 초안·면책·검증."""

from __future__ import annotations

import json
import re
from typing import Any

from app.services.legal_case_report_mapper import normalize_case_report
from app.services.openai_client import get_summary_model, post_json

LEGAL_DISCLAIMER_TRANSCRIPT = (
    "본 문서는 AI가 전사문을 바탕으로 작성한 「상담·미팅 정리 및 가능 시나리오 초안」이며, "
    "변호사·법무사 등 자격 있는 전문가의 법률 자문, 소송·분쟁 대응 전략, "
    "또는 어떠한 법적 효력을 대체하지 않습니다. "
    "확정적 법률 판단·법조문·판례 인용은 반드시 전문가 검토 후 별도 문서로 작성되어야 합니다."
)

LEGAL_DISCLAIMER_DOCUMENT = (
    "본 문서는 AI가 업로드된 PDF·DOCX 등 문서에서 추출한 텍스트를 바탕으로 작성한 "
    "「분쟁·사건 정리 및 가능 시나리오 초안」이며, "
    "변호사·법무사 등 자격 있는 전문가의 법률 자문, 소송·분쟁 대응 전략, "
    "또는 어떠한 법적 효력을 대체하지 않습니다. "
    "추출 누락·OCR 오류·스캔본 미지원으로 원문과 차이가 있을 수 있으므로 반드시 원본 대조가 필요합니다."
)

# 하위 호환
LEGAL_DISCLAIMER = LEGAL_DISCLAIMER_TRANSCRIPT

ALLOWED_CONFIDENCE = {"high", "medium", "low"}
ALLOWED_CERTAINTY = {"confirmed", "alleged", "inferred"}
MIN_EVIDENCE_QUOTE_LEN = 8


def _source_labels(input_mode: str) -> dict[str, str]:
    if input_mode == "document":
        return {
            "source_label": "추출된 문서 텍스트",
            "source_basis": "문서 원문",
            "quote_basis": "추출 텍스트",
            "disclaimer": LEGAL_DISCLAIMER_DOCUMENT,
            "drafter_role": "분쟁·사건 자료 정리",
            "summary_fallback": "업로드 문서",
        }
    return {
        "source_label": "전사 텍스트",
        "source_basis": "전사",
        "quote_basis": "전사문",
        "disclaimer": LEGAL_DISCLAIMER_TRANSCRIPT,
        "drafter_role": "법률 상담·미팅",
        "summary_fallback": "법률 상담",
    }


def _normalize_string_list(items: Any, *, max_items: int | None = None) -> list[str]:
    if not isinstance(items, list):
        return []

    normalized: list[str] = []
    for item in items:
        text = str(item).strip()
        if text:
            normalized.append(text)
        if max_items is not None and len(normalized) >= max_items:
            break
    return normalized


def _normalize_participants(raw: Any) -> list[dict[str, str]]:
    if not isinstance(raw, list):
        return []

    participants: list[dict[str, str]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        role = str(item.get("role", "")).strip()
        name = str(item.get("name_or_description", "")).strip()
        if role or name:
            participants.append(
                {
                    "role": role or "역할 미상",
                    "name_or_description": name or "명칭 미상",
                }
            )
    return participants


def _normalize_for_quote_match(text: str) -> str:
    """OCR·띄어쓰기 오차를 줄이기 위한 정규화."""
    cleaned = re.sub(r"\s+", "", text)
    cleaned = re.sub(r"[^\w가-힣]", "", cleaned, flags=re.UNICODE)
    return cleaned.lower()


def _quote_in_transcript(quote: str, transcript: str) -> bool:
    if not quote:
        return False
    if quote in transcript:
        return True

    compact_quote = _normalize_for_quote_match(quote)
    compact_transcript = _normalize_for_quote_match(transcript)
    if not compact_quote:
        return False
    if compact_quote in compact_transcript:
        return True

    # OCR 깨짐 대비: 인용문의 핵심 조각(8자+)이 원문에 있으면 부분 매칭
    if len(compact_quote) >= 16:
        mid = len(compact_quote) // 2
        chunks = [
            compact_quote[:12],
            compact_quote[mid - 6 : mid + 6],
            compact_quote[-12:],
        ]
        hits = sum(1 for chunk in chunks if len(chunk) >= 8 and chunk in compact_transcript)
        return hits >= 2

    return False


def _normalize_confirmed_facts(
    raw: Any,
    transcript: str,
    *,
    quote_basis: str,
) -> tuple[list[dict[str, str]], list[str]]:
    if not isinstance(raw, list):
        return [], []

    facts: list[dict[str, str]] = []
    warnings: list[str] = []

    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            continue

        statement = str(item.get("statement", "")).strip()
        evidence_quote = str(item.get("evidence_quote", "")).strip()

        if not statement:
            continue

        if not evidence_quote:
            warnings.append(
                f"확인된 사실 #{index}: {quote_basis} 인용 없음. 원문 대조가 필요합니다."
            )
        elif len(evidence_quote) < MIN_EVIDENCE_QUOTE_LEN:
            warnings.append(
                f"확인된 사실 #{index}: 인용문이 너무 짧습니다. 원문 대조가 필요합니다."
            )
        elif not _quote_in_transcript(evidence_quote, transcript):
            warnings.append(
                f"확인된 사실 #{index}: {quote_basis} 인용 대조 실패(OCR 오차 가능). "
                f"내용을 반드시 검토하세요."
            )

        facts.append({"statement": statement, "evidence_quote": evidence_quote})

    return facts, warnings


def _normalize_timeline(
    raw: Any,
    transcript: str,
    *,
    quote_basis: str,
) -> tuple[list[dict[str, str]], list[str]]:
    if not isinstance(raw, list):
        return [], []

    rows: list[dict[str, str]] = []
    warnings: list[str] = []

    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            continue

        certainty = str(item.get("certainty", "confirmed")).strip().lower()
        if certainty not in ALLOWED_CERTAINTY:
            certainty = "inferred"

        description = str(item.get("description", "")).strip()
        evidence_quote = str(item.get("evidence_quote", "")).strip()
        date_or_period = str(item.get("date_or_period", "")).strip()

        if not description:
            continue

        if certainty == "confirmed" and not evidence_quote:
            warnings.append(f"사실관계 타임라인 #{index}: 확인(confirmed) 항목에 인용이 없습니다.")
            continue

        if evidence_quote and not _quote_in_transcript(evidence_quote, transcript):
            warnings.append(f"사실관계 타임라인 #{index}: {quote_basis} 인용 대조 실패.")

        rows.append(
            {
                "sequence": str(item.get("sequence", index)),
                "date_or_period": date_or_period or "일시 미상",
                "description": description,
                "evidence_quote": evidence_quote,
                "certainty": certainty,
            }
        )

    return rows[:20], warnings


def _normalize_claims(
    raw: Any,
    transcript: str,
    *,
    quote_basis: str,
) -> tuple[list[dict[str, str]], list[str]]:
    if not isinstance(raw, list):
        return [], []

    claims: list[dict[str, str]] = []
    warnings: list[str] = []

    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            continue

        party = str(item.get("party", "")).strip() or "주체 미상"
        position = str(item.get("position", "")).strip()
        evidence_quote = str(item.get("evidence_quote", "")).strip()
        note = str(item.get("note", "")).strip()

        if not position:
            continue

        if not evidence_quote:
            warnings.append(
                f"주장·입장 #{index}: {quote_basis} 인용이 없습니다. 원문 대조가 필요합니다."
            )
        elif not _quote_in_transcript(evidence_quote, transcript):
            warnings.append(
                f"주장·입장 #{index}: {quote_basis} 인용 대조 실패(OCR 오차 가능). 원문 대조 필요."
            )

        claims.append(
            {
                "party": party,
                "position": position,
                "evidence_quote": evidence_quote,
                "note": note,
            }
        )

    return claims[:15], warnings


def _normalize_disputed(raw: Any) -> list[dict[str, str]]:
    if not isinstance(raw, list):
        return []

    items: list[dict[str, str]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        statement = str(item.get("statement", "")).strip()
        reason = str(item.get("reason", "")).strip()
        if statement:
            items.append({"statement": statement, "reason": reason or "근거 불충분"})
    return items[:15]


def _normalize_scenarios(raw: Any) -> list[dict[str, str]]:
    if not isinstance(raw, list):
        return []

    scenarios: list[dict[str, str]] = []
    for index, item in enumerate(raw[:3], start=1):
        if not isinstance(item, dict):
            continue

        confidence = str(item.get("confidence", "low")).strip().lower()
        if confidence not in ALLOWED_CONFIDENCE:
            confidence = "low"

        scenario_id = str(item.get("id", "")).strip() or chr(ord("A") + index - 1)
        title = str(item.get("title", "")).strip() or f"시나리오 {scenario_id}"
        premise = str(item.get("premise", "")).strip()
        possible_outcome = str(item.get("possible_outcome", "")).strip()
        risks = str(item.get("risks", "")).strip()
        evidence_basis = str(item.get("evidence_basis", "")).strip()
        legal_considerations = str(item.get("legal_considerations", "")).strip()
        procedural_next_steps = str(item.get("procedural_next_steps", "")).strip()

        if not premise and not possible_outcome:
            continue

        scenarios.append(
            {
                "id": scenario_id,
                "title": title,
                "premise": premise,
                "possible_outcome": possible_outcome,
                "risks": risks,
                "evidence_basis": evidence_basis,
                "legal_considerations": legal_considerations,
                "procedural_next_steps": procedural_next_steps,
                "confidence": confidence,
            }
        )

    return scenarios


def _normalize_case_records(raw: Any) -> list[dict[str, str]]:
    if not isinstance(raw, list):
        return []

    records: list[dict[str, str]] = []
    for item in raw:
        if isinstance(item, dict):
            case_kind = str(item.get("case_kind", "")).strip()
            case_number = str(item.get("case_number", "")).strip()
            result_or_status = str(item.get("result_or_status", "")).strip()
            if case_kind or case_number or result_or_status:
                records.append(
                    {
                        "case_kind": case_kind or "사건 종류 미상",
                        "case_number": case_number or "사건번호 미상",
                        "result_or_status": result_or_status or "결과·진행상태 미상",
                    }
                )
        elif isinstance(item, str) and item.strip():
            records.append(
                {
                    "case_kind": "기재 항목",
                    "case_number": item.strip(),
                    "result_or_status": "",
                }
            )
    return records[:10]


def _normalize_dispute_intake(raw: Any, header: dict[str, Any]) -> dict[str, Any]:
    intake = raw if isinstance(raw, dict) else {}

    matter_title = str(intake.get("matter_title", "")).strip() or str(header.get("matter_title", "")).strip()

    return {
        "matter_title": matter_title,
        "client_name_and_status": str(intake.get("client_name_and_status", "")).strip(),
        "opponent_name_and_status": str(intake.get("opponent_name_and_status", "")).strip(),
        "related_company_or_site": str(intake.get("related_company_or_site", "")).strip(),
        "dispute_start_timing": str(intake.get("dispute_start_timing", "")).strip(),
        "dispute_core_cause": str(intake.get("dispute_core_cause", "")).strip(),
        "ongoing_civil_or_criminal_cases": str(
            intake.get("ongoing_civil_or_criminal_cases", "")
        ).strip(),
        "case_numbers_and_results": _normalize_case_records(intake.get("case_numbers_and_results")),
        "opponent_problematic_conduct": _normalize_string_list(
            intake.get("opponent_problematic_conduct"),
            max_items=15,
        ),
        "secured_evidence": _normalize_string_list(intake.get("secured_evidence"), max_items=20),
        "missing_materials": _normalize_string_list(intake.get("missing_materials"), max_items=20),
        "client_desired_outcome": str(intake.get("client_desired_outcome", "")).strip(),
        "urgent_review_items": _normalize_string_list(intake.get("urgent_review_items"), max_items=15),
    }


def _dispute_intake_has_content(intake: dict[str, Any]) -> bool:
    if intake.get("matter_title"):
        return True
    string_fields = [
        "client_name_and_status",
        "opponent_name_and_status",
        "related_company_or_site",
        "dispute_start_timing",
        "dispute_core_cause",
        "ongoing_civil_or_criminal_cases",
        "client_desired_outcome",
    ]
    if any(intake.get(field) for field in string_fields):
        return True
    list_fields = [
        "case_numbers_and_results",
        "opponent_problematic_conduct",
        "secured_evidence",
        "missing_materials",
        "urgent_review_items",
    ]
    return any(intake.get(field) for field in list_fields)


def _dispute_scenario_rules(labels: dict[str, str], *, input_mode: str) -> str:
    source_basis = labels["source_basis"]
    quote_basis = labels["quote_basis"]
    drafter_role = labels["drafter_role"]

    rules = f"""당신은 한국어 {drafter_role} 자료를 「분쟁·사건 정리 및 가능 시나리오 초안」 형식으로 작성하는 보조 도구입니다.
출력은 법률 문서(사건 개요/분쟁 정리)에 준하는 문어체·객관적 서술을 사용하되, AI 초안임을 전제로 합니다.

【분쟁 사건 접수 카드 — dispute_intake 필수 작성】
아래 13개 항목을 dispute_intake 객체에 채울 것. {source_basis}에 없으면 「미상」「확인 필요」로 두고 questions_to_confirm·missing_materials에도 반영.
- matter_title: 사건명
- client_name_and_status: 의뢰인 성명 및 지위
- opponent_name_and_status: 상대방 성명 및 지위
- related_company_or_site: 관련 회사 또는 현장
- dispute_start_timing: 분쟁의 시작 시점
- dispute_core_cause: 분쟁의 핵심 원인
- ongoing_civil_or_criminal_cases: 현재 진행 중인 민사소송 또는 형사사건(없으면 「없음」 또는 「미상」)
- case_numbers_and_results: 각 사건의 사건번호 및 결과·진행상태 배열
- opponent_problematic_conduct: 상대방의 문제 행위(배열)
- secured_evidence: 확보된 증거(배열, 문서명·성격 포함)
- missing_materials: 아직 부족한 자료(배열)
- client_desired_outcome: 고객이 원하는 최종 조치
- urgent_review_items: 긴급하게 검토해야 할 사항(배열, 시효·가처분·제출기한 등)

【분쟁 사건 정리 — 핵심 목표】
- 목적: 소송·분쟁 대응을 위한 「사실·쟁점·입장·가능 전개」 초안. 법률 자문·승패 예측이 아님.
- parties: {source_basis}에 나타난 당사자 역할을 식별(원고/피고, 채권자/채무자, 임대인/임차인, 사용자/근로자, 매도인/매수인 등).
- dispute_stage: 자료만으로 추정 가능한 단계(협상/내용증명/조정/소송 제기/답변/항소 등). 불명확하면 「단계 확인 필요」.
- amounts·dates: {source_basis}에 숫자·일자가 있을 때만 기재. 없으면 questions_to_confirm에 넣을 것.

【문체·서술 규칙】
1) 확인된 사실: 「~하였다」「~라고 기재되어 있다」 등 3인칭·과거형 문어체. 추측·단정 금지.
2) 미확인·분쟁: 「~라고 주장한다({source_basis} 기준)」「확인 필요」 등으로 한정.
3) 시나리오·가능 결과: 반드시 「~할 가능성이 있다」「~할 수 있다」 등 추정 표현. 승소·패소·무죄·유죄·승소확률 단정 금지.
4) executive_summary: 4~6문장. (1) 분쟁 개요 (2) 핵심 쟁점 (3) 확인·미확인 구분 (4) 절차·후속 검토 방향.
5) DOCX 출력용 서술: dispute_intake·overview·배열 항목(opponent_problematic_conduct, secured_evidence 등)·confirmed_facts.statement·claims_and_positions.position·legal_issues·scenarios 각 필드는 불릿·키워드 나열이 아니라 완결된 한국어 문장(문어체)으로 작성할 것. 단답형 「계약 위반」 대신 「상대방이 ○○ 조항을 위반한 것으로 기재되어 있다」 형식.

【사실·근거 분리 — 최우선】
5) confirmed_facts: {source_basis}에 실제로 등장한 내용만. evidence_quote는 {quote_basis}에서 연속된 문장을 그대로 발췌(8자 이상).
6) factual_timeline: 시간순 정리. certainty=confirmed는 evidence_quote 필수. alleged=당사자 주장, inferred=맥락 추론(인용 없어도 됨).
7) claims_and_positions: 각 당사자의 「청구·항변·주장·입장」. evidence_quote 필수. note에 근거 문서명·조항 힌트 가능.
8) disputed_or_unverified: {source_basis}만으로 확인 불가·문서 간 상충·금액·일자 불일치. reason에 「문서 간 상충」「일자 불명」「인용 없음」 등 명시.

【법률 쟁점·시나리오 — 환각 금지】
9) legal_issues: {source_basis}에서 드러난 쟁점만. 형식: 「○○ 여부(예: 계약 해제·이행지체·손해배상·대여금 반환·임대차 보증금·부당해고·퇴직금)」.
10) scenarios: 최대 3개(A/B/C). 각 시나리오는 서로 다른 전제를 가질 것. 권장 프레임:
    - A: 현재 자료상 청구·주장이 비교적 뒷받침될 수 있는 전개(전제·증거 근거 명시)
    - B: 증거 부족·상대방 항변·입증 책임 등으로 불리할 수 있는 전개
    - C: 조정·화해·합의·이행권고 등 비소송적 해결 가능 전개
11) scenarios.legal_considerations: 일반적 검토 영역만(계약 해석, 위반·해제, 과실·인과관계, 손해 범위, 소멸시효, 관할·당사자). 조문·판례는 {source_basis}에 문자 그대로 있을 때만.
12) scenarios.procedural_next_steps: 내용증명→조정/화해→지급명령/소송→답변→항소 등. {source_basis}에 언급된 절차 우선, 없으면 「검토 필요」 수준으로만.
13) scenarios.evidence_basis: 어떤 문서·진술·금액·일자에 근거하는지 구체적으로(환각 금지).

【금지】
14) {source_basis}에 없는 날짜·금액·당사자·계약 조항·증거·법조문·판례·승소율·법원명·판결 결과 창작 금지.
15) 「확실히」「반드시」「100%」 등 확정적 법률 판단 표현 금지.
16) 불확실하면 questions_to_confirm·disputed_or_unverified·risks_and_cautions에 기재.

【기타】
17) required_documents: missing_materials와 연계. {source_basis}에 없거나 미첨부로 보이는 추가 필요 자료.
18) follow_up_tasks: client_desired_outcome·urgent_review_items와 연계한 구체적 행동.
19) risks_and_cautions: urgent_review_items·소멸시효·입증책임·증거보전 등.
20) document_header.matter_title은 dispute_intake.matter_title과 동일하게 맞출 것.
21) JSON만 출력. 스키마 외 키 추가 금지."""

    if input_mode == "document":
        rules += f"""

【문서 묶음(분쟁 자료) 추가 규칙】
21) 여러 문서가 ===== 문서 N/M: 파일명 ===== 구분으로 합쳐져 있다. 파일명·문서 성격을 구분해 정리할 것.
22) PDF [p.N] 표기가 있으면 evidence_quote·타임라인에 페이지 맥락을 반영할 것.
23) document_header.consultation_type: 문서 성격을 복수 표기 가능(예: 「계약서·내용증명·대화 캡처」).
24) 문서 유형별 정리: 계약/합의, 내용증명·통지, 청구·독촉, 소장·답변서, 거래내역, 기타 증빙.
25) secured_evidence에는 업로드된 문서 파일명·성격을 반영할 것.
26) 문서 간 모순(금액·일자·당사자 명칭·의무 내용)이 있으면 disputed_or_unverified에 반드시 기재.
27) 스캔·추출 누락 가능성이 있는 항목은 certainty=inferred 또는 disputed로 처리하고 단정하지 말 것."""

    if input_mode == "transcript":
        rules += """

【상담 전사 추가 규칙】
21) 발화자가 불명확하면 participants·dispute_intake.client_name_and_status 등에 역할 중심으로 기재.
22) 구두 진술과 확정 사실을 구분. 「~라고 진술하였다」 vs 「~로 확인된다」.
23) 상담에서 고객이 원하는 조치가 언급되면 client_desired_outcome에 반영."""

    return rules


def _build_messages(transcript: str, *, input_mode: str = "transcript") -> list[dict[str, str]]:
    labels = _source_labels(input_mode)
    schema = (
        "{"
        '"dispute_intake": {'
        '"matter_title": "string", '
        '"client_name_and_status": "string", '
        '"opponent_name_and_status": "string", '
        '"related_company_or_site": "string", '
        '"dispute_start_timing": "string", '
        '"dispute_core_cause": "string", '
        '"ongoing_civil_or_criminal_cases": "string", '
        '"case_numbers_and_results": [{"case_kind": "string", "case_number": "string", '
        '"result_or_status": "string"}], '
        '"opponent_problematic_conduct": ["string"], '
        '"secured_evidence": ["string"], '
        '"missing_materials": ["string"], '
        '"client_desired_outcome": "string", '
        '"urgent_review_items": ["string"]}, '
        '"document_header": {"matter_title": "string", "consultation_type": "string", '
        '"recorded_at_hint": "string"}, '
        '"overview": {"topic": "string", "participants": [{"role": "string", '
        '"name_or_description": "string"}], "consultation_context": "string"}, '
        '"factual_timeline": [{"sequence": 1, "date_or_period": "string", '
        '"description": "string", "evidence_quote": "string", '
        '"certainty": "confirmed|alleged|inferred"}], '
        '"confirmed_facts": [{"statement": "string", "evidence_quote": "string"}], '
        '"claims_and_positions": [{"party": "string", "position": "string", '
        '"evidence_quote": "string", "note": "string"}], '
        '"disputed_or_unverified": [{"statement": "string", "reason": "string"}], '
        '"legal_issues": ["string"], '
        '"scenarios": [{"id": "A", "title": "string", "premise": "string", '
        '"legal_considerations": "string", "possible_outcome": "string", '
        '"procedural_next_steps": "string", "risks": "string", '
        '"evidence_basis": "string", "confidence": "high|medium|low"}], '
        '"risks_and_cautions": ["string"], '
        '"questions_to_confirm": ["string"], '
        '"required_documents": ["string"], '
        '"follow_up_tasks": ["string"], '
        '"executive_summary": "string", '
        '"case_report": {'
        '"title": "string", "subtitle": "string", '
        '"part1": {'
        '"case_name": "string", '
        '"client_rows": [{"label": "string", "value": "string"}], '
        '"opponents": [{"role": "string", "rows": [{"label": "string", "value": "string"}]}], '
        '"related_site": [{"label": "string", "value": "string"}], '
        '"dispute_start": "string", '
        '"dispute_causes": ["string"], '
        '"litigation_status": [{"label": "string", "value": "string"}]}, '
        '"part2": {'
        '"fact_summary": "string", '
        '"issues": [{"title": "string", "body": "string", "citation": "string", '
        '"application": "string"}], '
        '"remedy_table": [{"path": "string", "content": "string", "effectiveness": "string"}], '
        '"strategy_bullets": ["string"]}, '
        '"part3": {'
        '"title": "string", "intro": "string", '
        '"steps": [{"title": "string", "bullets": ["string"], "comment": "string"}]}, '
        '"part4": {'
        '"steps_table": [{"step": "string", "action": "string", '
        '"legal_basis": "string", "purpose": "string"}], '
        '"limitations": ["string"], "disclaimer_note": "string"}}'
        "}"
    )

    rules = _dispute_scenario_rules(labels, input_mode=input_mode)
    report_rules = """
【DOCX 4부 보고서 case_report — 필수】
다운로드용 전문 법률 보고서 본문이다. 아래 구조를 반드시 채울 것. 자료에 없으면 value에 「(공란 — …)」.
제1부 part1 (7항목 고정):
1) case_name 2) client_rows(info표) 3) opponents(가/나/다 분리 가능) 4) related_site(구분|내용)
5) dispute_start(서술) 6) dispute_causes(bullets) 7) litigation_status — 라벨 고정:
사건번호 및 결과 / 상대방의 문제행위 / 확보된 증거 / 부족한 자료 / 의뢰인이 원하는 최종 조치 / 긴급한 검토 사항
제2부 part2: fact_summary, issues(쟁점별 title·body·citation·application), remedy_table, strategy_bullets
제3부 part3: 사건 성격에 맞는 title(예: 증거 확정 및 소송 절차), intro, steps(Step N. …)
제4부 part4: steps_table(단계|조치|법적 근거|목적), limitations, disclaimer_note
법조문·판례 번호는 원문에 명시된 것만 citation에 넣는다. 원문에 없으면 citation을 비우거나 「원문 미기재 — 변호사 확인」.
[OCR]/[OCR-AI] 구간은 오타가 많을 수 있다. 깨진 문자열을 사실로 단정하지 말고, 읽히는 범위만 쓰고 불확실하면 공란·확인 필요로 표시.
여러 문서가 있으면 텍스트가 깨끗한 문서(보고서·계약 정리본)를 우선 근거로 삼고, 카톡 캡처 OCR은 보조 증거로만 사용.
"""

    return [
        {
            "role": "system",
            "content": (
                "당신은 한국어 분쟁·사건 「법률 시나리오·전략 보고서」 초안을 작성하는 신중한 보조 도구입니다. "
                "JSON만 출력하세요. "
                "원문에 없는 법조문·판례·날짜·금액·당사자·승패를 창작하지 마세요. "
                "확인된 사실과 추측(시나리오)을 엄격히 분리하세요. "
                "각 서술 필드는 불릿 키워드가 아니라 완결된 한국어 문어체 문장으로 작성하세요.\n"
                f"Schema:\n{schema}\n\n{rules}\n{report_rules}"
            ),
        },
        {
            "role": "user",
            "content": f"{labels['source_label']}:\n{transcript}",
        },
    ]


def _parse_and_validate(
    content: str,
    transcript: str,
    *,
    input_mode: str = "transcript",
) -> dict[str, Any]:
    labels = _source_labels(input_mode)
    quote_basis = labels["quote_basis"]
    source_basis = labels["source_basis"]

    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as error:
        raise RuntimeError("GPT legal scenario response is not valid JSON.") from error

    if not isinstance(parsed, dict):
        raise RuntimeError("GPT legal scenario response must be a JSON object.")

    overview_raw = parsed.get("overview", {})
    overview = overview_raw if isinstance(overview_raw, dict) else {}

    header_raw = parsed.get("document_header", {})
    header = header_raw if isinstance(header_raw, dict) else {}

    dispute_intake = _normalize_dispute_intake(parsed.get("dispute_intake"), header)
    if dispute_intake.get("matter_title"):
        header = {**header, "matter_title": dispute_intake["matter_title"]}

    confirmed_facts, fact_warnings = _normalize_confirmed_facts(
        parsed.get("confirmed_facts"),
        transcript,
        quote_basis=quote_basis,
    )
    timeline, timeline_warnings = _normalize_timeline(
        parsed.get("factual_timeline"),
        transcript,
        quote_basis=quote_basis,
    )
    claims, claim_warnings = _normalize_claims(
        parsed.get("claims_and_positions"),
        transcript,
        quote_basis=quote_basis,
    )
    disputed = _normalize_disputed(parsed.get("disputed_or_unverified"))
    scenarios = _normalize_scenarios(parsed.get("scenarios"))

    accuracy_warnings = fact_warnings + timeline_warnings + claim_warnings
    if not confirmed_facts and not timeline:
        accuracy_warnings.append(
            f"{source_basis}에서 확인 가능한 사실·타임라인을 추출하지 못했습니다. 원문을 직접 검토하세요."
        )
    if not scenarios:
        accuracy_warnings.append(
            "가능 시나리오를 생성하지 못했습니다. 쟁점·질문 목록을 우선 검토하세요."
        )
    if not _dispute_intake_has_content(dispute_intake):
        accuracy_warnings.append(
            "분쟁 사건 접수 카드(dispute_intake) 항목이 비어 있습니다. 사건명·당사자·증거를 원문과 대조하세요."
        )
    if input_mode == "document" and not disputed:
        accuracy_warnings.append(
            "문서 간 상충·미확인 항목이 비어 있습니다. 금액·일자·당사자 표기를 원본과 대조하세요."
        )

    legal_scenario = {
        "disclaimer": labels["disclaimer"],
        "dispute_intake": dispute_intake,
        "document_header": {
            "matter_title": str(header.get("matter_title", "")).strip(),
            "consultation_type": str(header.get("consultation_type", "")).strip(),
            "recorded_at_hint": str(header.get("recorded_at_hint", "")).strip(),
        },
        "overview": {
            "topic": str(overview.get("topic", "")).strip(),
            "participants": _normalize_participants(overview.get("participants")),
            "consultation_context": str(overview.get("consultation_context", "")).strip(),
        },
        "factual_timeline": timeline,
        "confirmed_facts": confirmed_facts,
        "claims_and_positions": claims,
        "disputed_or_unverified": disputed,
        "legal_issues": _normalize_string_list(parsed.get("legal_issues")),
        "scenarios": scenarios,
        "risks_and_cautions": _normalize_string_list(parsed.get("risks_and_cautions")),
        "questions_to_confirm": _normalize_string_list(parsed.get("questions_to_confirm")),
        "required_documents": _normalize_string_list(parsed.get("required_documents")),
        "follow_up_tasks": _normalize_string_list(parsed.get("follow_up_tasks")),
        "accuracy_warnings": accuracy_warnings,
    }

    executive_summary = str(parsed.get("executive_summary", "")).strip()
    if not executive_summary:
        matter = (
            dispute_intake.get("matter_title")
            or legal_scenario["document_header"]["matter_title"]
            or legal_scenario["overview"]["topic"]
        )
        executive_summary = (
            f"{matter or labels['summary_fallback']}에 대한 AI 분쟁·시나리오 초안입니다. "
            f"아래 확인된 사실·주장·가능 시나리오는 {source_basis} 근거와 대조하여 반드시 검토하세요."
        )

    # 화면 preview용 summary를 legal에 넣어 mapper fallback에 사용
    legal_scenario["summary"] = executive_summary
    legal_scenario["case_report"] = normalize_case_report(
        parsed.get("case_report"),
        legal=legal_scenario,
    )

    return {
        "summary_type": "legal_scenario",
        "summary": executive_summary,
        "decisions": legal_scenario["legal_issues"],
        "tasks": legal_scenario["follow_up_tasks"],
        "assignees": [
            p["name_or_description"]
            for p in legal_scenario["overview"]["participants"]
            if p["name_or_description"] != "명칭 미상"
        ],
        "legal_scenario": legal_scenario,
    }


def generate_legal_scenario_summary(
    transcript: str,
    *,
    input_mode: str = "transcript",
) -> dict[str, Any]:
    if not transcript.strip():
        raise ValueError("Transcript is empty.")

    model = get_summary_model()

    payload = post_json(
        "/chat/completions",
        {
            "model": model,
            "messages": _build_messages(transcript, input_mode=input_mode),
            "response_format": {"type": "json_object"},
            "temperature": 0.1,
            "max_tokens": 16000,
        },
        timeout=300,
    )

    choices = payload.get("choices", [])
    if not choices:
        raise RuntimeError("GPT returned no legal scenario result.")

    message = choices[0].get("message", {})
    content = message.get("content", "")

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("GPT legal scenario content is empty.")

    result = _parse_and_validate(content, transcript, input_mode=input_mode)
    result["model"] = payload.get("model", model)
    return result
