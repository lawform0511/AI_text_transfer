"""legal_scenario JSON → 4부 case_report 구조로 정규화."""

from __future__ import annotations

from typing import Any


def _str(value: Any) -> str:
    return str(value or "").strip()


def _list_str(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [_str(item) for item in value if _str(item)]


def _rows_from_dict_list(raw: Any) -> list[dict[str, str]]:
    if not isinstance(raw, list):
        return []
    rows: list[dict[str, str]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        label = _str(item.get("label") or item.get("key") or item.get("구분"))
        value = _str(item.get("value") or item.get("내용") or item.get("content"))
        if label or value:
            rows.append({"label": label or "항목", "value": value})
    return rows


def normalize_case_report(
    raw: Any,
    *,
    legal: dict[str, Any],
) -> dict[str, Any]:
    """GPT case_report + 기존 legal_scenario 필드를 합쳐 완성된 보고서 dict를 만든다."""
    report = raw if isinstance(raw, dict) else {}
    intake = legal.get("dispute_intake") or {}
    header = legal.get("document_header") or {}
    overview = legal.get("overview") or {}

    title = _str(report.get("title")) or _str(header.get("matter_title")) or _str(
        intake.get("matter_title")
    ) or "법률 사건 시나리오·전략 보고서"
    subtitle = _str(report.get("subtitle")) or _str(overview.get("topic"))
    site_line = _str(report.get("site_line")) or _str(intake.get("related_company_or_site"))
    sources_line = _str(report.get("sources_line"))

    part1_raw = report.get("part1") if isinstance(report.get("part1"), dict) else {}
    part1 = {
        "case_name": _str(part1_raw.get("case_name"))
        or _str(intake.get("matter_title"))
        or title,
        "client_rows": _rows_from_dict_list(part1_raw.get("client_rows"))
        or [
            {
                "label": "성명(상호)·지위",
                "value": _str(intake.get("client_name_and_status"))
                or "(공란 — 자료에 의뢰인 성명·지위 없음)",
            },
            {
                "label": "계약 목적물·관련",
                "value": _str(intake.get("related_company_or_site"))
                or "(공란 — 관련 현장·목적물 표기 없음)",
            },
        ],
        "opponent_intro": _str(part1_raw.get("opponent_intro")),
        "opponents": [],
        "related_site": _rows_from_dict_list(part1_raw.get("related_site"))
        or [
            {
                "label": "관련 현장·회사",
                "value": _str(intake.get("related_company_or_site"))
                or "(공란 — 관련 현장·회사 표기 없음)",
            },
        ],
        "dispute_start": _str(part1_raw.get("dispute_start"))
        or _str(intake.get("dispute_start_timing"))
        or _str(overview.get("consultation_context"))
        or "(공란 — 분쟁 시작점 서술 없음)",
        "dispute_causes": _list_str(part1_raw.get("dispute_causes"))
        or _list_str(intake.get("opponent_problematic_conduct"))
        or ([_str(intake.get("dispute_core_cause"))] if _str(intake.get("dispute_core_cause")) else []),
        "litigation_status": _rows_from_dict_list(part1_raw.get("litigation_status")),
    }

    opponents_raw = part1_raw.get("opponents")
    if isinstance(opponents_raw, list) and opponents_raw:
        for opp in opponents_raw:
            if not isinstance(opp, dict):
                continue
            part1["opponents"].append(
                {
                    "role": _str(opp.get("role")) or "상대방",
                    "rows": _rows_from_dict_list(opp.get("rows")),
                }
            )
    else:
        part1["opponents"] = [
            {
                "role": "(가) 주된 상대방 — 시행사",
                "rows": [
                    {
                        "label": "성명·지위",
                        "value": _str(intake.get("opponent_name_and_status"))
                        or "(공란 — 분양계약서 미확보로 상대방 법인 특정 불가)",
                    }
                ],
            }
        ]

    if not part1["litigation_status"]:
        part1["litigation_status"] = [
            {
                "label": "사건번호 및 결과",
                "value": _str(intake.get("ongoing_civil_or_criminal_cases"))
                or "(공란 — 제출 자료상 계속 중인 사건 없음 또는 미확인)",
            },
            {
                "label": "상대방의 문제행위",
                "value": " / ".join(_list_str(intake.get("opponent_problematic_conduct")))
                or "(공란 — 상대방 문제행위 서술 없음)",
            },
            {
                "label": "확보된 증거",
                "value": " / ".join(_list_str(intake.get("secured_evidence")))
                or "(공란 — 확보 증거 목록 없음)",
            },
            {
                "label": "부족한 자료",
                "value": " / ".join(_list_str(intake.get("missing_materials")))
                or "(공란 — 부족 자료 목록 없음)",
            },
            {
                "label": "의뢰인이 원하는 최종 조치",
                "value": _str(intake.get("client_desired_outcome"))
                or "(공란 — 의뢰인 최종 의사 확인 필요)",
            },
            {
                "label": "긴급한 검토 사항",
                "value": " / ".join(_list_str(intake.get("urgent_review_items")))
                or "(공란 — 긴급 검토 항목 없음)",
            },
        ]

    part2_raw = report.get("part2") if isinstance(report.get("part2"), dict) else {}
    issues: list[dict[str, str]] = []
    for item in part2_raw.get("issues") or []:
        if not isinstance(item, dict):
            continue
        citation = _str(item.get("citation"))
        citation_title = _str(item.get("citation_title"))
        issues.append(
            {
                "title": _str(item.get("title")),
                "body": _str(item.get("body")),
                "citation_title": citation_title,
                "citation": citation,
                "application": _str(item.get("application")),
            }
        )

    remedy_table: list[dict[str, str]] = []
    for item in part2_raw.get("remedy_table") or []:
        if not isinstance(item, dict):
            continue
        remedy_table.append(
            {
                "path": _str(item.get("path") or item.get("경로")),
                "content": _str(item.get("content") or item.get("내용")),
                "effectiveness": _str(item.get("effectiveness") or item.get("실효성")),
            }
        )

    fact_summary = _str(part2_raw.get("fact_summary")) or _str(legal.get("summary")) or _str(
        overview.get("consultation_context")
    )
    strategy_bullets = _list_str(part2_raw.get("strategy_bullets")) or _list_str(
        legal.get("follow_up_tasks")
    )

    part3_raw = report.get("part3") if isinstance(report.get("part3"), dict) else {}
    steps: list[dict[str, Any]] = []
    for item in part3_raw.get("steps") or []:
        if not isinstance(item, dict):
            continue
        grid_headers = item.get("grid_headers") if isinstance(item.get("grid_headers"), list) else []
        grid_rows_raw = item.get("grid_rows") if isinstance(item.get("grid_rows"), list) else []
        grid_rows = []
        for row in grid_rows_raw:
            if isinstance(row, list):
                grid_rows.append([_str(c) for c in row])
            elif isinstance(row, dict):
                grid_rows.append([_str(v) for v in row.values()])
        steps.append(
            {
                "title": _str(item.get("title")),
                "bullets": _list_str(item.get("bullets")),
                "comment": _str(item.get("comment")),
                "grid_headers": [_str(h) for h in grid_headers],
                "grid_rows": grid_rows,
            }
        )

    choice_table: list[dict[str, str]] = []
    for item in part3_raw.get("choice_table") or []:
        if not isinstance(item, dict):
            continue
        choice_table.append(
            {
                "option": _str(item.get("option") or item.get("선택지")),
                "pros": _str(item.get("pros") or item.get("장점")),
                "cons": _str(item.get("cons") or item.get("단점·위험") or item.get("단점")),
            }
        )

    part4_raw = report.get("part4") if isinstance(report.get("part4"), dict) else {}
    steps_table: list[dict[str, str]] = []
    for item in part4_raw.get("steps_table") or []:
        if not isinstance(item, dict):
            continue
        steps_table.append(
            {
                "step": _str(item.get("step") or item.get("단계")),
                "action": _str(item.get("action") or item.get("조치")),
                "legal_basis": _str(item.get("legal_basis") or item.get("법적 근거")),
                "purpose": _str(item.get("purpose") or item.get("목적")),
            }
        )

    limitations = _list_str(part4_raw.get("limitations")) or _list_str(
        legal.get("risks_and_cautions")
    )

    return {
        "title": title,
        "subtitle": subtitle,
        "site_line": site_line,
        "sources_line": sources_line,
        "part1": part1,
        "part2": {
            "fact_summary": fact_summary or "(공란 — 사실관계 요약 없음)",
            "issues": issues,
            "remedy_table": remedy_table,
            "strategy_bullets": strategy_bullets,
        },
        "part3": {
            "title": _str(part3_raw.get("title"))
            or "분양계약 취소·손해배상 청구를 위한 증거 확정 및 소송 절차",
            "intro": _str(part3_raw.get("intro")),
            "steps": steps,
            "choice_table": choice_table,
        },
        "part4": {
            "steps_table": steps_table,
            "limitations": limitations,
            "disclaimer_note": _str(part4_raw.get("disclaimer_note"))
            or (
                "본 보고서는 제출된 증거자료만을 기초로 작성된 잠정적 검토 의견이다. "
                "승소 또는 회수를 보장하지 아니하며, 실제 법적 조치는 담당 변호사의 "
                "최종 검토를 거쳐 진행되어야 한다."
            ),
        },
    }
