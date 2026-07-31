"""Stage 4 — 목표 보고서 밀도 기준 검증."""

from __future__ import annotations

import re
from typing import Any


BANNED_PHRASES = (
    "미상",
    "가능할 수 있다",
    "여부 검토 필요",
    "법적 자문 요청",
    "관련자",
    "관계자 등",
    "전문가 상담",
    "살펴볼 필요가 있다",
)


def _walk_strings(obj: Any, path: str = "") -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(obj, str):
        found.append((path or "$", obj))
    elif isinstance(obj, dict):
        for key, value in obj.items():
            if str(key).startswith("_"):
                continue
            found.extend(_walk_strings(value, f"{path}.{key}" if path else key))
    elif isinstance(obj, list):
        for idx, value in enumerate(obj):
            found.extend(_walk_strings(value, f"{path}[{idx}]"))
    return found


def _all_text(report: dict[str, Any]) -> str:
    return "\n".join(text for _, text in _walk_strings(report))


def validate_case_report(
    case_report: dict[str, Any],
    *,
    full_payload: dict[str, Any] | None = None,
) -> list[str]:
    errors: list[str] = []
    payload = full_payload or {"case_report": case_report}
    report = case_report if isinstance(case_report, dict) else {}
    part1 = report.get("part1") if isinstance(report.get("part1"), dict) else {}
    part2 = report.get("part2") if isinstance(report.get("part2"), dict) else {}
    part3 = report.get("part3") if isinstance(report.get("part3"), dict) else {}
    part4 = report.get("part4") if isinstance(report.get("part4"), dict) else {}

    for name, part in (("part1", part1), ("part2", part2), ("part3", part3), ("part4", part4)):
        if not part:
            errors.append(f"S1: {name} 누락")

    case_name = str(part1.get("case_name") or "")
    if len(case_name) < 60:
        errors.append(f"S2: part1.case_name 너무 짧음({len(case_name)} < 60)")

    opponents = part1.get("opponents") or []
    if not isinstance(opponents, list) or len(opponents) < 4:
        errors.append(f"S2: part1.opponents {len(opponents) if isinstance(opponents, list) else 0}개 < 4")

    causes = part1.get("dispute_causes") or []
    if len(causes) < 6:
        errors.append(f"S2: dispute_causes {len(causes)}개 < 6")
    short_causes = [i for i, c in enumerate(causes) if len(str(c).strip()) < 200]
    if short_causes:
        errors.append(
            f"S2b: dispute_causes 분량 미달 항목 {len(short_causes)}개 "
            f"(각 200자+ — 주체·시기·매체·행위·동기·수법이 문장으로 드러날 것. "
            f"'누가:' 라벨 강제 아님)"
        )

    dispute_start = str(part1.get("dispute_start") or "")
    if len(dispute_start) < 300:
        errors.append(f"S2: dispute_start {len(dispute_start)}자 < 300")

    site = part1.get("related_site") or []
    if len(site) < 5:
        errors.append(f"S2: related_site {len(site)}행 < 5")

    for idx, row in enumerate(part4.get("steps_table") or []):
        if not isinstance(row, dict):
            continue
        step = str(row.get("step") or "").strip()
        if not re.fullmatch(r"\d+", step):
            errors.append(f"S5: part4.steps_table[{idx}].step이 숫자가 아님: {step!r}")

    if len(part4.get("steps_table") or []) < 7:
        errors.append(
            f"S5: part4.steps_table 행 수 부족({len(part4.get('steps_table') or [])} < 7)"
        )

    for path, text in _walk_strings(payload):
        for banned in BANNED_PHRASES:
            if banned in text:
                errors.append(f"C1: 금지어 {banned!r} @ {path}")

    issues = part2.get("issues") or []
    citations = [
        i
        for i in issues
        if isinstance(i, dict)
        and (str(i.get("citation") or "").strip() or str(i.get("citation_title") or "").strip())
    ]
    if len(citations) < 5:
        errors.append(f"C2: citation 있는 쟁점 {len(citations)}개 < 5")
    if len(issues) < 6:
        errors.append(f"C2: part2.issues {len(issues)}개 < 6")
    thin_issues = 0
    for issue in issues:
        if not isinstance(issue, dict):
            continue
        if len(str(issue.get("body") or "")) < 160 or len(str(issue.get("application") or "")) < 160:
            thin_issues += 1
    if thin_issues:
        errors.append(f"C2b: 쟁점 body/application 분량 미달 {thin_issues}개 (각 160자+)")

    strategies = part2.get("strategy_bullets") or []
    thin_strat = [i for i, s in enumerate(strategies) if len(str(s)) < 280]
    if len(strategies) < 5:
        errors.append(f"C2c: strategy_bullets {len(strategies)}개 < 5")
    if thin_strat:
        errors.append(f"C2c: 권고전략 분량 미달 {len(thin_strat)}개 (각 280자·5문장+)")

    text = _all_text(report)

    jo_hits = re.findall(r"제\d+조", text)
    if len(jo_hits) < 8:
        errors.append(f"C3: 조문 인용 {len(jo_hits)}회 < 8")

    if "2025다219673" not in text and "불리한 선례" not in text:
        errors.append("C4: 불리 선례(2025다219673 또는 '불리한 선례') 누락")

    case_hits = re.findall(r"\d{2,4}[가-힣]{1,3}\d+", text)
    if len(case_hits) < 2:
        errors.append(f"C4: 판례 사건번호 {len(case_hits)}개 < 2")

    sentences = [s.strip() for s in re.split(r"[\n.。]", text) if len(s.strip()) >= 40]
    seen: dict[str, int] = {}
    for sentence in sentences:
        key = re.sub(r"\s+", "", sentence)
        seen[key] = seen.get(key, 0) + 1
    for key, count in seen.items():
        if count >= 2:
            errors.append(f"C5: 동어반복({count}회): {key[:48]}…")
            break

    if text.count("(공란") > 14:
        errors.append(f"C6: 공란 출현 {text.count('(공란')}회 > 14")

    if len(text) < 8000:
        errors.append(f"C7: 본문 글자 수 {len(text)} < 8000")

    # 원문 인용(큰따옴표) 부족
    quote_marks = len(re.findall(r"[「」\"“”]", text))
    if quote_marks < 12:
        errors.append(f"C7b: 원문 인용 부호 {quote_marks}회 < 12")

    part3_title = str(part3.get("title") or "")
    if "취소" not in part3_title and "손해" not in part3_title:
        errors.append(f"C8: part3.title 사건 특화 부족: {part3_title!r}")

    steps = part3.get("steps") or []
    if len(steps) < 5:
        errors.append(f"C8: part3.steps {len(steps)}개 < 5")

    thin_comments = 0
    for idx, step in enumerate(steps):
        if not isinstance(step, dict):
            continue
        title = str(step.get("title") or "")
        if "법적 자문" in title:
            errors.append(f"C1/C8: part3.steps[{idx}] 금지어성 제목")
        comment = str(step.get("comment") or "")
        if len(comment) < 200:
            thin_comments += 1
    if thin_comments:
        errors.append(f"C8b: 실무 코멘트 분량 미달 {thin_comments}개 (각 200자+·이유·근거 포함)")

    remedy = part2.get("remedy_table") or []
    if len(remedy) < 6:
        errors.append(f"C9: remedy_table {len(remedy)}행 < 6")

    limitations = part4.get("limitations") or []
    if len(limitations) < 5:
        errors.append(f"C9: limitations {len(limitations)}개 < 5")

    return errors


def format_errors(errors: list[str]) -> str:
    return "\n".join(f"- {e}" for e in errors)
