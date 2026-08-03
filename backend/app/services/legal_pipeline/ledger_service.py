"""Stage 1 — 사실 원장(ledger.json) 추출. 법률 판단 금지."""

from __future__ import annotations

import re
from typing import Any

from app.services.legal_pipeline.llm_util import chat_json, split_source_chunks

QUOTE_NATURES = {"현재사실 단정", "미래예측", "의견", "권유"}


def _as_list(raw: Any) -> list[Any]:
    return raw if isinstance(raw, list) else []


def _str(value: Any) -> str:
    return str(value or "").strip()


def _normalize_ledger(raw: dict[str, Any]) -> dict[str, Any]:
    parties = []
    for item in _as_list(raw.get("parties")):
        if not isinstance(item, dict):
            continue
        parties.append(
            {
                "id": _str(item.get("id")),
                "표기": _str(item.get("표기") or item.get("name")),
                "역할추정": _str(item.get("역할추정") or item.get("role")),
                "근거": _str(item.get("근거") or item.get("evidence_id")),
                "비고": _str(item.get("비고") or item.get("note")),
            }
        )

    timeline = []
    for item in _as_list(raw.get("timeline")):
        if not isinstance(item, dict):
            continue
        timeline.append(
            {
                "id": _str(item.get("id")),
                "일시": _str(item.get("일시") or item.get("date")),
                "사건": _str(item.get("사건") or item.get("event")),
                "근거": _str(item.get("근거")),
            }
        )

    quotes = []
    for item in _as_list(raw.get("quotes")):
        if not isinstance(item, dict):
            continue
        nature = _str(item.get("성질") or item.get("nature"))
        if nature not in QUOTE_NATURES:
            nature = "의견"
        tags = item.get("쟁점태그") or item.get("tags") or []
        if not isinstance(tags, list):
            tags = [str(tags)]
        quotes.append(
            {
                "id": _str(item.get("id")),
                "출처": _str(item.get("출처") or item.get("source")),
                "화자": _str(item.get("화자") or item.get("speaker")),
                "원문": _str(item.get("원문") or item.get("text")),
                "성질": nature,
                "검증가능성": _str(item.get("검증가능성") or item.get("verifiability")),
                "쟁점태그": [str(t).strip() for t in tags if str(t).strip()],
            }
        )

    documents = []
    for item in _as_list(raw.get("documents")):
        if not isinstance(item, dict):
            continue
        documents.append(
            {
                "id": _str(item.get("id")),
                "명칭": _str(item.get("명칭") or item.get("name")),
                "보유여부": _str(item.get("보유여부") or item.get("status")),
                "필요이유": _str(item.get("필요이유") or item.get("why")),
            }
        )

    numbers = []
    for item in _as_list(raw.get("numbers")):
        if not isinstance(item, dict):
            continue
        numbers.append(
            {
                "id": _str(item.get("id")),
                "항목": _str(item.get("항목") or item.get("label")),
                "값": _str(item.get("값") or item.get("value")),
                "근거": _str(item.get("근거")),
            }
        )

    contradictions = []
    for item in _as_list(raw.get("contradictions")):
        if not isinstance(item, dict):
            continue
        evid = item.get("근거") or item.get("evidence_ids") or []
        if not isinstance(evid, list):
            evid = [str(evid)]
        contradictions.append(
            {
                "id": _str(item.get("id")),
                "설명": _str(item.get("설명") or item.get("description")),
                "근거": [str(e).strip() for e in evid if str(e).strip()],
            }
        )

    patterns = []
    for item in _as_list(raw.get("patterns")):
        if not isinstance(item, dict):
            continue
        evid = item.get("근거") or item.get("evidence_ids") or []
        if not isinstance(evid, list):
            evid = [str(evid)]
        patterns.append(
            {
                "id": _str(item.get("id")),
                "설명": _str(item.get("설명") or item.get("description")),
                "근거": [str(e).strip() for e in evid if str(e).strip()],
                "함의": _str(item.get("함의") or item.get("implication")),
            }
        )

    return {
        "parties": [p for p in parties if p["표기"] or p["역할추정"]],
        "timeline": [t for t in timeline if t["사건"]],
        "quotes": [q for q in quotes if q["원문"]],
        "documents": [d for d in documents if d["명칭"]],
        "numbers": [n for n in numbers if n["항목"] or n["값"]],
        "contradictions": [c for c in contradictions if c["설명"]],
        "patterns": [p for p in patterns if p["설명"]],
    }


def _merge_ledgers(parts: list[dict[str, Any]]) -> dict[str, Any]:
    merged: dict[str, Any] = {
        "parties": [],
        "timeline": [],
        "quotes": [],
        "documents": [],
        "numbers": [],
        "contradictions": [],
        "patterns": [],
    }
    seen_quotes: set[str] = set()
    for part in parts:
        for key in merged:
            for item in part.get(key) or []:
                if key == "quotes":
                    fingerprint = re.sub(r"\s+", "", item.get("원문", ""))[:80]
                    if fingerprint in seen_quotes:
                        continue
                    seen_quotes.add(fingerprint)
                merged[key].append(item)

    # ID 재부여
    for key, prefix in (
        ("parties", "P"),
        ("timeline", "T"),
        ("quotes", "E"),
        ("documents", "D"),
        ("numbers", "N"),
        ("contradictions", "X"),
        ("patterns", "Y"),
    ):
        for idx, item in enumerate(merged[key], start=1):
            item["id"] = f"{prefix}-{idx}"
    return merged


def _extract_chunk(chunk: str, *, chunk_label: str) -> dict[str, Any]:
    schema = (
        '{"parties":[{"id":"P-1","표기":"","역할추정":"","근거":"E-1","비고":""}],'
        '"timeline":[{"id":"T-1","일시":"","사건":"","근거":"E-1"}],'
        '"quotes":[{"id":"E-1","출처":"","화자":"","원문":"","성질":"현재사실 단정|미래예측|의견|권유",'
        '"검증가능성":"","쟁점태그":["대출한도"]}],'
        '"documents":[{"id":"D-1","명칭":"","보유여부":"확보|미확보","필요이유":""}],'
        '"numbers":[{"id":"N-1","항목":"","값":"","근거":"E-1"}],'
        '"contradictions":[{"id":"X-1","설명":"","근거":["E-1","E-2"]}],'
        '"patterns":[{"id":"Y-1","설명":"","근거":["E-1"],"함의":""}]}'
    )
    system = (
        "당신은 한국 상가·부동산 분양 분쟁 자료에서 사실만 채굴하는 리서치 어시스턴트다. "
        "법률 분석·승패 예측·법조문 인용은 금지다. "
        "절대 요약하지 말고 원문을 그대로 옮겨라. "
        '"대출 안내가 있었다"가 아니라 '
        '"소득이나 재산에는 관계없이 현재기준으로도 80까지 나옵니다"처럼 문장 그대로. '
        "성질: 현재사실 단정|미래예측|의견|권유 — 반드시. "
        "특히 추출: 대출%/보증금%/임대료 금액, 임차인·업종 확정 발언, 전매 확약, "
        "시리얼넘버, 직원 성명·직함, 시행사·신탁사·시공사 상호, 주소, "
        "차단 메시지, 녹취 금지, 동일 문구 반복. "
        "contradictions·patterns를 능동적으로 찾는다. "
        "quotes 목표 20개 이상. 10개 미만이면 실패다. JSON만 출력.\n"
        f"Schema:\n{schema}"
    )
    user = (
        f"아래 자료({chunk_label})를 처음부터 끝까지 읽고 ledger.json을 작성하라.\n\n"
        f"{chunk}"
    )
    parsed, _model = chat_json(
        [{"role": "system", "content": system}, {"role": "user", "content": user}],
        temperature=0,
        max_tokens=12288,
        # 사실 채굴은 호출이 많아 medium이면 분 단위로 늘어난다 → low
        reasoning_effort="low",
    )
    return _normalize_ledger(parsed)


def _enrich_cross_document(ledger: dict[str, Any], source_text: str) -> dict[str, Any]:
    """병합 후 contradictions·patterns를 전체 원장 기준으로 한 번 더 보강."""
    if len(ledger.get("quotes") or []) < 3:
        return ledger

    compact = {
        "parties": ledger.get("parties"),
        "quotes": [
            {"id": q["id"], "화자": q["화자"], "원문": q["원문"][:240], "성질": q["성질"]}
            for q in (ledger.get("quotes") or [])[:40]
        ],
        "numbers": ledger.get("numbers"),
        "existing_contradictions": ledger.get("contradictions"),
        "existing_patterns": ledger.get("patterns"),
    }
    system = (
        "너는 사실 원장의 교차 대조만 한다. 법률 판단 금지. "
        "같은 사람이 다르게 말한 것, 동일 문구의 반복 발송, 광고와 상담의 불일치를 찾아 "
        "contradictions·patterns 배열만 JSON으로 출력한다. "
        '형식: {"contradictions":[{"id":"X-..","설명":"","근거":["E-.."]}],'
        '"patterns":[{"id":"Y-..","설명":"","근거":["E-.."],"함의":""}]}'
    )
    user = (
        "기존 ledger 요약과 원문 일부를 보고 contradictions·patterns를 보강하라. "
        "이미 있는 항목과 중복되면 더 구체적인 쪽만 남겨라.\n\n"
        f"ledger:\n{compact}\n\n원문 발췌:\n{source_text[:12000]}"
    )
    try:
        parsed, _ = chat_json(
            [{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=0,
            max_tokens=4000,
            reasoning_effort="low",
        )
    except Exception:
        return ledger

    extra_c = _normalize_ledger(
        {"contradictions": parsed.get("contradictions"), "patterns": parsed.get("patterns")}
    )
    # merge unique by description
    seen_c = {c["설명"] for c in ledger["contradictions"]}
    for item in extra_c["contradictions"]:
        if item["설명"] and item["설명"] not in seen_c:
            ledger["contradictions"].append(item)
            seen_c.add(item["설명"])
    seen_p = {p["설명"] for p in ledger["patterns"]}
    for item in extra_c["patterns"]:
        if item["설명"] and item["설명"] not in seen_p:
            ledger["patterns"].append(item)
            seen_p.add(item["설명"])

    for idx, item in enumerate(ledger["contradictions"], start=1):
        item["id"] = f"X-{idx}"
    for idx, item in enumerate(ledger["patterns"], start=1):
        item["id"] = f"Y-{idx}"
    return ledger


def extract_ledger(source_text: str) -> dict[str, Any]:
    chunks = split_source_chunks(source_text)
    parts = [
        _extract_chunk(chunk, chunk_label=f"chunk {i}/{len(chunks)}")
        for i, chunk in enumerate(chunks, start=1)
    ]
    ledger = _merge_ledgers(parts) if len(parts) > 1 else parts[0]
    if len(chunks) > 1 or len(ledger.get("quotes") or []) >= 5:
        ledger = _enrich_cross_document(ledger, source_text)

    quote_count = len(ledger.get("quotes") or [])
    # 인용이 얇으면 전체 텍스트로 한 번 더 채굴
    if quote_count < 12 and len(source_text) > 400:
        retry = _extract_chunk(
            source_text[:48000],
            chunk_label="full-retry-thin-quotes",
        )
        ledger = _merge_ledgers([ledger, retry])
        ledger = _enrich_cross_document(ledger, source_text)
        quote_count = len(ledger.get("quotes") or [])

    ledger["_meta"] = {
        "quote_count": quote_count,
        "chunk_count": len(chunks),
        "thin_quotes": quote_count < 12,
    }
    return ledger
