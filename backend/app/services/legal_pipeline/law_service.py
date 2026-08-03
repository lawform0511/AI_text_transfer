"""Stage 2 — 법령·판례 매핑 (카탈로그 ID만 허용)."""

from __future__ import annotations

from typing import Any

from app.services.legal_pipeline.law_library import (
    catalog_for_prompt,
    default_law_bundle,
    resolve_precedent,
    resolve_statute,
)
from app.services.legal_pipeline.llm_util import chat_json


def _collect_tags(ledger: dict[str, Any]) -> list[str]:
    tags: list[str] = []
    for quote in ledger.get("quotes") or []:
        for tag in quote.get("쟁점태그") or []:
            t = str(tag).strip()
            if t and t not in tags:
                tags.append(t)
    return tags


def build_law_json(ledger: dict[str, Any]) -> dict[str, Any]:
    tags = _collect_tags(ledger)
    base = default_law_bundle()

    try:
        parsed, _ = chat_json(
            [
                {
                    "role": "system",
                    "content": (
                        "한국 상가·부동산 분양 허위고지 사건의 법리 매핑 보조다. "
                        "카탈로그 id만 선택한다. 사건번호·조문 창작 금지. "
                        "불리 선례 P-2025다219673을 반드시 포함한다. "
                        'JSON: {"selected_statutes":[{"id":"S-...","적용":"..."}],'
                        '"selected_precedents":[{"id":"P-...","적용":"..."}]}'
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"쟁점태그: {tags}\n"
                        f"모순: {[c.get('설명') for c in (ledger.get('contradictions') or [])[:10]]}\n"
                        f"패턴: {[p.get('설명') for p in (ledger.get('patterns') or [])[:10]]}\n"
                        f"인용성질: {[q.get('성질') for q in (ledger.get('quotes') or [])[:20]]}\n\n"
                        f"{catalog_for_prompt()}\n\n"
                        "법령 8개 이상, 판례 3개 이상(불리 1개 포함)을 고르고 "
                        "각 적용을 이 사건 사실(ledger)에 맞춰 2~3문장으로 써라."
                    ),
                },
            ],
            temperature=0.1,
            max_tokens=5000,
            reasoning_effort="low",
        )
    except Exception:
        return base

    statutes: list[dict[str, Any]] = []
    for item in parsed.get("selected_statutes") or []:
        if not isinstance(item, dict):
            continue
        resolved = resolve_statute(str(item.get("id") or "").strip())
        if not resolved:
            continue
        statutes.append(
            {
                **resolved,
                "적용": str(item.get("적용") or "").strip()
                or "본건 쟁점에 적용한다.",
            }
        )

    precedents: list[dict[str, Any]] = []
    for item in parsed.get("selected_precedents") or []:
        if not isinstance(item, dict):
            continue
        resolved = resolve_precedent(str(item.get("id") or "").strip())
        if not resolved:
            continue
        precedents.append(
            {
                **resolved,
                "적용": str(item.get("적용") or "").strip()
                or resolved.get("대응")
                or "",
            }
        )

    # 기본 세트와 병합(누락 보강)
    by_id = {s["id"]: s for s in statutes}
    for s in base["statutes"]:
        by_id.setdefault(s["id"], s)
    statutes = list(by_id.values())

    by_pid = {p["id"]: p for p in precedents}
    for p in base["precedents"]:
        by_pid.setdefault(p["id"], p)
    # 불리 선례 강제
    adverse = resolve_precedent("P-2025다219673")
    if adverse and "P-2025다219673" not in by_pid:
        by_pid["P-2025다219673"] = {**adverse, "적용": adverse["대응"]}
    precedents = list(by_pid.values())

    return {
        "statutes": statutes,
        "precedents": precedents,
        "source": "curated_catalog",
        "note": base["note"],
    }
