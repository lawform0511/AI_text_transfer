"""법률 시나리오(추측) 요약 — 전사 근거 분리·법률 문서형 정리·면책·검증."""

from __future__ import annotations

import json
import re
from typing import Any

from app.services.openai_client import get_chat_model, post_json

LEGAL_DISCLAIMER = (
    "본 문서는 AI가 전사문을 바탕으로 작성한 「상담·미팅 정리 및 가능 시나리오 초안」이며, "
    "변호사·법무사 등 자격 있는 전문가의 법률 자문, 소송·분쟁 대응 전략, "
    "또는 어떠한 법적 효력을 대체하지 않습니다. "
    "확정적 법률 판단·법조문·판례 인용은 반드시 전문가 검토 후 별도 문서로 작성되어야 합니다."
)

ALLOWED_CONFIDENCE = {"high", "medium", "low"}
ALLOWED_CERTAINTY = {"confirmed", "alleged", "inferred"}
MIN_EVIDENCE_QUOTE_LEN = 8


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


def _quote_in_transcript(quote: str, transcript: str) -> bool:
    if not quote:
        return False
    if quote in transcript:
        return True
    # 공백·줄바꿈 차이 허용
    compact_quote = re.sub(r"\s+", "", quote)
    compact_transcript = re.sub(r"\s+", "", transcript)
    return compact_quote in compact_transcript


def _normalize_confirmed_facts(raw: Any, transcript: str) -> tuple[list[dict[str, str]], list[str]]:
    if not isinstance(raw, list):
        return [], []

    facts: list[dict[str, str]] = []
    warnings: list[str] = []

    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            continue

        statement = str(item.get("statement", "")).strip()
        evidence_quote = str(item.get("evidence_quote", "")).strip()

        if not statement or not evidence_quote:
            warnings.append(
                f"확인된 사실 #{index}: 전사 인용(evidence_quote) 없이 제외했습니다."
            )
            continue

        if len(evidence_quote) < MIN_EVIDENCE_QUOTE_LEN:
            warnings.append(
                f"확인된 사실 #{index}: 인용문이 너무 짧습니다. 원문 대조가 필요합니다."
            )

        if not _quote_in_transcript(evidence_quote, transcript):
            warnings.append(
                f"확인된 사실 #{index}: 전사문에서 인용문을 찾지 못했습니다. "
                f"내용을 반드시 검토하세요."
            )

        facts.append({"statement": statement, "evidence_quote": evidence_quote})

    return facts, warnings


def _normalize_timeline(raw: Any, transcript: str) -> tuple[list[dict[str, str]], list[str]]:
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
            warnings.append(f"사실관계 타임라인 #{index}: 확인( confirmed ) 항목에 인용이 없습니다.")
            continue

        if evidence_quote and not _quote_in_transcript(evidence_quote, transcript):
            warnings.append(f"사실관계 타임라인 #{index}: 전사 인용 대조 실패.")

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


def _normalize_claims(raw: Any, transcript: str) -> tuple[list[dict[str, str]], list[str]]:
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
            warnings.append(f"주장·입장 #{index}: 전사 인용 없이 제외했습니다.")
            continue

        if not _quote_in_transcript(evidence_quote, transcript):
            warnings.append(f"주장·입장 #{index}: 전사 인용 대조 실패.")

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


def _build_messages(transcript: str) -> list[dict[str, str]]:
    schema = (
        "{"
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
        '"executive_summary": "string"'
        "}"
    )

    rules = """당신은 한국어 법률 상담·미팅 전사를 「상담기록·사건정리 초안」 형식으로 작성하는 보조 도구입니다.
출력은 법률 문서(상담기록/사건 개요)에 준하는 문어체·객관적 서술을 사용하되, AI 초안임을 전제로 합니다.

【문체·서술 규칙】
1) 확인된 사실: 「~하였다」「~라고 진술하였다」 등 3인칭·과거형 문어체. 추측·단정 금지.
2) 미확인·분쟁: 「~라고 주장한다(전사 기준)」「확인 필요」 등으로 한정.
3) 시나리오·가능 결과: 반드시 「~할 가능성이 있다」「~할 수 있다」 등 추정 표현. 승소·패소·무죄·유죄 단정 금지.
4) executive_summary: 4~6문장. (1) 사건 개요 (2) 핵심 쟁점 (3) 확인·미확인 구분 (4) 후속 조치 방향.

【사실·근거 분리 — 최우선】
5) confirmed_facts: 전사에 실제로 등장한 내용만. evidence_quote는 전사문에서 연속된 문장을 그대로 발췌(8자 이상).
6) factual_timeline: 시간순 정리. certainty=confirmed는 evidence_quote 필수. alleged=당사자 주장, inferred=맥락 추론(인용 없어도 됨).
7) claims_and_positions: 의뢰인·상대방·참석자 등의 「주장·입장」. evidence_quote 필수.
8) disputed_or_unverified: 전사만으로 확인 불가·상충하는 내용. reason에 「인용 없음」「일자 불명」 등 명시.

【법률 영역 — 환각 금지】
9) legal_issues: 전사에서 드러난 쟁점만. 형식: 「○○ 여부(예: 계약 해제·손해배상·임금·퇴직금 등)」 — 구체적 법조문 번호·판례 번호·판결 결과 창작 금지.
10) scenarios.legal_considerations: 일반적 검토 영역만(예: 「계약 해석 및 위반 여부」「과실·인과관계」「소멸시효」). 조문·판례는 전사에 문자 그대로 있을 때만 인용.
11) scenarios.procedural_next_steps: 내용증명·조정·소송·신고 등 절차적 후속. 전사에 언급된 것 우선, 없으면 일반적 검토 항목으로 기재.

【금지】
12) 전사에 없는 날짜·금액·당사자·계약서·증거·법조문·판례·승소율·법원명 창작 금지.
13) 「확실히」「반드시」「100%」 등 확정적 법률 판단 표현 금지.
14) 불확실하면 questions_to_confirm·disputed_or_unverified에 기재.

【기타】
15) required_documents: 전사에서 언급되었거나 쟁점 해결에 필요한 자료(계약서, 카카오톡, 통장내역 등).
16) follow_up_tasks: 구체적 행동(자료 수집, 추가 상담, 기한 확인 등).
17) JSON만 출력. 스키마 외 키 추가 금지."""

    return [
        {
            "role": "system",
            "content": (
                "You are a careful Korean legal-meeting memo drafter. "
                "Return JSON only. Never invent statutes, cases, dates, amounts, or facts.\n"
                f"Schema:\n{schema}\n\n{rules}"
            ),
        },
        {
            "role": "user",
            "content": f"전사 텍스트:\n{transcript}",
        },
    ]


def _parse_and_validate(content: str, transcript: str) -> dict[str, Any]:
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

    confirmed_facts, fact_warnings = _normalize_confirmed_facts(
        parsed.get("confirmed_facts"),
        transcript,
    )
    timeline, timeline_warnings = _normalize_timeline(parsed.get("factual_timeline"), transcript)
    claims, claim_warnings = _normalize_claims(parsed.get("claims_and_positions"), transcript)
    disputed = _normalize_disputed(parsed.get("disputed_or_unverified"))
    scenarios = _normalize_scenarios(parsed.get("scenarios"))

    accuracy_warnings = fact_warnings + timeline_warnings + claim_warnings
    if not confirmed_facts and not timeline:
        accuracy_warnings.append(
            "전사에서 확인 가능한 사실·타임라인을 추출하지 못했습니다. 원문을 직접 검토하세요."
        )
    if not scenarios:
        accuracy_warnings.append(
            "가능 시나리오를 생성하지 못했습니다. 쟁점·질문 목록을 우선 검토하세요."
        )

    legal_scenario = {
        "disclaimer": LEGAL_DISCLAIMER,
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
        matter = legal_scenario["document_header"]["matter_title"] or legal_scenario["overview"]["topic"]
        executive_summary = (
            f"{matter or '법률 상담'} 전사에 대한 AI 상담기록·시나리오 초안입니다. "
            "아래 확인된 사실·주장·가능 시나리오는 전사 근거와 대조하여 반드시 검토하세요."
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


def generate_legal_scenario_summary(transcript: str) -> dict[str, Any]:
    if not transcript.strip():
        raise ValueError("Transcript is empty.")

    payload = post_json(
        "/chat/completions",
        {
            "model": get_chat_model(),
            "messages": _build_messages(transcript),
            "response_format": {"type": "json_object"},
            "temperature": 0.1,
        },
    )

    choices = payload.get("choices", [])
    if not choices:
        raise RuntimeError("GPT returned no legal scenario result.")

    message = choices[0].get("message", {})
    content = message.get("content", "")

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("GPT legal scenario content is empty.")

    result = _parse_and_validate(content, transcript)
    result["model"] = payload.get("model", get_chat_model())
    return result
