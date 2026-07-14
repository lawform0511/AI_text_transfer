"""연녹·회색 PPT 템플릿 — Job 데이터 + 도형·이미지 커스터."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from app.services.pptx_theme import ASSETS_DIR, asset_path, color, korean_font, load_ppt_theme

BASE_DIR = Path(__file__).resolve().parents[2]
DOCUMENT_DIR = BASE_DIR / "storage" / "documents"

SUMMARY_TYPE_LABELS: dict[str, str] = {
    "basic": "기본 요약",
    "meeting": "회의록",
    "decision": "결정사항/할일 정리",
    "presentation": "발표자료 개요",
    "legal_scenario": "법률 시나리오(추측) 초안",
}


def _doc_title(job: dict[str, Any]) -> str:
    summary_type = job.get("summary_type") or "basic"
    label = SUMMARY_TYPE_LABELS.get(summary_type, "요약 문서")
    original = job.get("original_filename") or "음성 파일"
    return f"{label} - {original}"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def _chunk(items: list[str], size: int) -> list[list[str]]:
    if not items:
        return []
    return [items[index : index + size] for index in range(0, len(items), size)]


def _today_label() -> str:
    return datetime.now().strftime("%Y.%m.%d")


def _blank_slide(presentation: Presentation):
    layout = presentation.slide_layouts[6]
    return presentation.slides.add_slide(layout)


def _set_slide_bg(slide, fill_rgb) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = fill_rgb


def _add_rect(slide, left, top, width, height, fill_rgb, *, line: bool = False):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_rgb
    if not line:
        shape.line.fill.background()
    return shape


def _add_oval(slide, left, top, size, fill_rgb, *, alpha: float = 1.0):
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, left, top, size, size)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_rgb
    shape.line.fill.background()
    return shape


def _add_textbox(
    slide,
    left,
    top,
    width,
    height,
    text: str,
    *,
    theme: dict[str, Any],
    size: int = 14,
    bold: bool = False,
    font_color_key: str = "gray_700",
    align=PP_ALIGN.LEFT,
):
    box = slide.shapes.add_textbox(left, top, width, height)
    frame = box.text_frame
    frame.word_wrap = True
    paragraph = frame.paragraphs[0]
    paragraph.text = text
    paragraph.alignment = align
    run = paragraph.runs[0]
    run.font.name = korean_font(theme)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color(theme, font_color_key)
    return box


def _add_bullets(
    slide,
    left,
    top,
    width,
    height,
    items: list[str],
    *,
    theme: dict[str, Any],
    size: int = 12,
    empty: str = "항목 없음",
):
    box = slide.shapes.add_textbox(left, top, width, height)
    frame = box.text_frame
    frame.word_wrap = True
    lines = items or [empty]
    for index, item in enumerate(lines):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.text = str(item)
        paragraph.level = 0
        if paragraph.runs:
            run = paragraph.runs[0]
        else:
            run = paragraph.add_run()
            run.text = str(item)
        run.font.name = korean_font(theme)
        run.font.size = Pt(size)
        run.font.color.rgb = color(theme, "gray_700")
    return box


def _footer_bar(slide, theme: dict[str, Any]) -> None:
    if not (theme.get("decorations") or {}).get("footer_bar", True):
        return
    _add_rect(slide, Inches(0), SLIDE_H - Inches(0.12), SLIDE_W, Inches(0.12), color(theme, "olive"))


def _add_logo(slide, theme: dict[str, Any], *, left=Inches(0.35), top=Inches(0.25)) -> None:
    logo = asset_path(theme, "logo")
    if logo:
        slide.shapes.add_picture(str(logo), left, top, width=Inches(1.1))


def _section_header(slide, theme: dict[str, Any], number: str, title: str) -> None:
    decorations = theme.get("decorations") or {}
    if decorations.get("section_accent_bar", True):
        _add_rect(slide, Inches(0.55), Inches(0.55), Inches(0.08), Inches(0.55), color(theme, "olive"))

    _add_textbox(
        slide,
        Inches(0.75),
        Inches(0.45),
        Inches(1.2),
        Inches(0.7),
        number,
        theme=theme,
        size=34,
        bold=False,
        font_color_key="olive",
    )
    _add_textbox(
        slide,
        Inches(1.85),
        Inches(0.55),
        Inches(10.5),
        Inches(0.6),
        title,
        theme=theme,
        size=22,
        bold=True,
        font_color_key="gray_900",
    )
    _add_logo(slide, theme, left=Inches(11.8), top=Inches(0.35))


def _slide_title(
    presentation: Presentation,
    theme: dict[str, Any],
    *,
    headline: str,
    subtitle: str,
    footer_left: str,
    footer_right: str,
) -> None:
    slide = _blank_slide(presentation)
    _set_slide_bg(slide, color(theme, "gray_50"))

    decorations = theme.get("decorations") or {}
    if decorations.get("title_corner_circle", True):
        _add_oval(slide, Inches(10.8), Inches(-0.8), Inches(3.2), color(theme, "olive_muted"))
        _add_oval(slide, Inches(11.5), Inches(0.2), Inches(1.6), color(theme, "olive_light"))

    watermark = asset_path(theme, "title_watermark")
    if watermark:
        slide.shapes.add_picture(str(watermark), Inches(9.5), Inches(1.2), width=Inches(3.0))

    _add_logo(slide, theme)
    _add_textbox(
        slide,
        Inches(0.9),
        Inches(1.6),
        Inches(2.5),
        Inches(0.4),
        "CASE REPORT",
        theme=theme,
        size=11,
        font_color_key="olive",
    )
    _add_textbox(
        slide,
        Inches(0.9),
        Inches(2.1),
        Inches(11.5),
        Inches(1.2),
        headline,
        theme=theme,
        size=34,
        bold=True,
        font_color_key="gray_900",
    )
    _add_textbox(
        slide,
        Inches(0.9),
        Inches(3.5),
        Inches(11.0),
        Inches(0.8),
        subtitle,
        theme=theme,
        size=16,
        font_color_key="gray_700",
    )

    band = _add_rect(slide, Inches(0), Inches(6.35), SLIDE_W, Inches(1.15), color(theme, "olive"))
    band.line.fill.background()
    _add_textbox(
        slide,
        Inches(0.9),
        Inches(6.55),
        Inches(4),
        Inches(0.4),
        footer_left,
        theme=theme,
        size=11,
        font_color_key="white",
    )
    _add_textbox(
        slide,
        Inches(8.5),
        Inches(6.55),
        Inches(4),
        Inches(0.4),
        footer_right,
        theme=theme,
        size=11,
        bold=True,
        font_color_key="white",
        align=PP_ALIGN.RIGHT,
    )
    _footer_bar(slide, theme)


def _slide_toc(presentation: Presentation, theme: dict[str, Any], items: list[tuple[str, str]]) -> None:
    slide = _blank_slide(presentation)
    _set_slide_bg(slide, color(theme, "white"))

    _add_rect(slide, Inches(0), Inches(0), Inches(4.6), SLIDE_H, color(theme, "olive"))
    sidebar_image = asset_path(theme, "toc_sidebar")
    if sidebar_image:
        slide.shapes.add_picture(str(sidebar_image), Inches(2.8), Inches(5.2), width=Inches(1.6))
    _add_textbox(
        slide,
        Inches(0.8),
        Inches(2.8),
        Inches(3.5),
        Inches(0.8),
        "목차",
        theme=theme,
        size=30,
        bold=True,
        font_color_key="white",
    )
    _add_textbox(
        slide,
        Inches(0.8),
        Inches(3.5),
        Inches(3.5),
        Inches(0.4),
        "CONTENTS",
        theme=theme,
        size=11,
        font_color_key="white",
    )

    top = Inches(0.85)
    for number, label in items:
        _add_textbox(
            slide,
            Inches(5.0),
            top,
            Inches(0.7),
            Inches(0.35),
            number,
            theme=theme,
            size=12,
            bold=True,
            font_color_key="olive",
        )
        _add_textbox(
            slide,
            Inches(5.7),
            top,
            Inches(7.0),
            Inches(0.35),
            label,
            theme=theme,
            size=13,
            font_color_key="gray_700",
        )
        _add_rect(slide, Inches(5.0), top + Inches(0.42), Inches(7.8), Inches(0.01), color(theme, "gray_100"))
        top += Inches(0.55)

    _footer_bar(slide, theme)


def _slide_section_bullets(
    presentation: Presentation,
    theme: dict[str, Any],
    *,
    number: str,
    title: str,
    items: list[str],
    quote: str | None = None,
    suffix: str = "",
) -> None:
    limits = theme.get("limits") or {}
    chunk_size = int(limits.get("bullets_per_slide", 5))
    chunks = _chunk(items, chunk_size) or [[]]

    for chunk_index, chunk in enumerate(chunks):
        slide = _blank_slide(presentation)
        _set_slide_bg(slide, color(theme, "white"))
        section_title = title if chunk_index == 0 else f"{title} (계속)"
        _section_header(slide, theme, number, section_title + suffix)

        content_top = Inches(1.35)
        if quote and chunk_index == 0:
            quote_box = _add_rect(
                slide,
                Inches(0.75),
                content_top,
                Inches(11.8),
                Inches(0.75),
                color(theme, "olive_muted"),
            )
            quote_box.line.fill.background()
            _add_textbox(
                slide,
                Inches(0.95),
                content_top + Inches(0.12),
                Inches(11.4),
                Inches(0.55),
                quote,
                theme=theme,
                size=11,
                font_color_key="gray_700",
            )
            content_top += Inches(0.95)

        _add_bullets(
            slide,
            Inches(0.9),
            content_top,
            Inches(11.5),
            Inches(5.5),
            chunk,
            theme=theme,
            size=12,
        )
        _footer_bar(slide, theme)


def _slide_two_columns(
    presentation: Presentation,
    theme: dict[str, Any],
    *,
    number: str,
    title: str,
    left_title: str,
    left_items: list[str],
    right_title: str,
    right_items: list[str],
) -> None:
    slide = _blank_slide(presentation)
    _set_slide_bg(slide, color(theme, "white"))
    _section_header(slide, theme, number, title)

    for index, (col_title, col_items, left_pos) in enumerate(
        [
            (left_title, left_items, Inches(0.75)),
            (right_title, right_items, Inches(6.95)),
        ]
    ):
        card = _add_rect(
            slide,
            left_pos,
            Inches(1.45),
            Inches(5.9),
            Inches(5.2),
            color(theme, "gray_50" if index == 0 else "olive_muted"),
        )
        card.line.color.rgb = color(theme, "olive" if index == 1 else "gray_100")
        _add_textbox(
            slide,
            left_pos + Inches(0.2),
            Inches(1.6),
            Inches(5.4),
            Inches(0.4),
            col_title,
            theme=theme,
            size=14,
            bold=True,
            font_color_key="olive_dark" if index == 1 else "gray_700",
        )
        _add_bullets(
            slide,
            left_pos + Inches(0.25),
            Inches(2.05),
            Inches(5.3),
            Inches(4.3),
            col_items,
            theme=theme,
            size=11,
        )

    _footer_bar(slide, theme)


def _slide_scenario_cards(
    presentation: Presentation,
    theme: dict[str, Any],
    *,
    number: str,
    title: str,
    scenarios: list[dict[str, Any]],
) -> None:
    slide = _blank_slide(presentation)
    _set_slide_bg(slide, color(theme, "white"))
    _section_header(slide, theme, number, title)

    card_width = Inches(3.7)
    gap = Inches(0.35)
    left_start = Inches(0.75)
    for index, scenario in enumerate(scenarios[:3]):
        left = left_start + index * (card_width + gap)
        card = _add_rect(slide, left, Inches(1.55), card_width, Inches(5.0), color(theme, "olive_muted"))
        card.line.color.rgb = color(theme, "olive")
        sid = scenario.get("id", "?")
        stitle = scenario.get("title", "")
        confidence = scenario.get("confidence", "low")
        _add_textbox(
            slide,
            left + Inches(0.15),
            Inches(1.7),
            card_width - Inches(0.3),
            Inches(0.35),
            f"[{sid}] {stitle}",
            theme=theme,
            size=11,
            bold=True,
            font_color_key="olive_dark",
        )
        _add_textbox(
            slide,
            left + Inches(0.15),
            Inches(2.05),
            card_width - Inches(0.3),
            Inches(0.25),
            f"신뢰도: {confidence}",
            theme=theme,
            size=9,
            font_color_key="gray_500",
        )
        body_lines = []
        if scenario.get("possible_outcome"):
            body_lines.append(f"전개: {scenario['possible_outcome']}")
        if scenario.get("premise"):
            body_lines.append(f"전제: {scenario['premise']}")
        if scenario.get("risks"):
            body_lines.append(f"리스크: {scenario['risks']}")
        _add_bullets(
            slide,
            left + Inches(0.15),
            Inches(2.4),
            card_width - Inches(0.25),
            Inches(3.9),
            body_lines,
            theme=theme,
            size=9,
        )

    _footer_bar(slide, theme)


def _slide_qa(presentation: Presentation, theme: dict[str, Any], number: str) -> None:
    slide = _blank_slide(presentation)
    _set_slide_bg(slide, color(theme, "gray_50"))
    _section_header(slide, theme, number, "질문과 답변")
    _add_textbox(
        slide,
        Inches(2.5),
        Inches(3.0),
        Inches(8.5),
        Inches(1.5),
        "Q   &   A",
        theme=theme,
        size=54,
        font_color_key="olive",
        align=PP_ALIGN.CENTER,
    )
    _add_textbox(
        slide,
        Inches(2.5),
        Inches(4.5),
        Inches(8.5),
        Inches(0.5),
        "질문에 대한 답변 시간을 마련하겠습니다.",
        theme=theme,
        size=14,
        font_color_key="gray_700",
        align=PP_ALIGN.CENTER,
    )
    _footer_bar(slide, theme)


def _slide_thanks(
    presentation: Presentation,
    theme: dict[str, Any],
    *,
    footer_left: str,
    footer_right: str,
) -> None:
    slide = _blank_slide(presentation)
    _set_slide_bg(slide, color(theme, "olive"))
    _add_textbox(
        slide,
        Inches(2.0),
        Inches(2.4),
        Inches(9.3),
        Inches(0.6),
        "THANK YOU!",
        theme=theme,
        size=18,
        font_color_key="white",
        align=PP_ALIGN.CENTER,
    )
    _add_textbox(
        slide,
        Inches(2.0),
        Inches(3.1),
        Inches(9.3),
        Inches(1.0),
        "감사합니다",
        theme=theme,
        size=40,
        bold=True,
        font_color_key="white",
        align=PP_ALIGN.CENTER,
    )
    _add_rect(slide, Inches(0), Inches(6.35), SLIDE_W, Inches(1.15), color(theme, "olive_dark"))
    _add_textbox(slide, Inches(0.9), Inches(6.55), Inches(4), Inches(0.4), footer_left, theme=theme, size=11, font_color_key="white")
    _add_textbox(
        slide,
        Inches(8.5),
        Inches(6.55),
        Inches(4),
        Inches(0.4),
        footer_right,
        theme=theme,
        size=11,
        bold=True,
        font_color_key="white",
        align=PP_ALIGN.RIGHT,
    )
    _footer_bar(slide, theme)


def _intake_lines(intake: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    mapping = [
        ("사건명", intake.get("matter_title")),
        ("의뢰인", intake.get("client_name_and_status")),
        ("상대방", intake.get("opponent_name_and_status")),
        ("관련 회사·현장", intake.get("related_company_or_site")),
        ("분쟁 시작", intake.get("dispute_start_timing")),
        ("핵심 원인", intake.get("dispute_core_cause")),
        ("진행 중 사건", intake.get("ongoing_civil_or_criminal_cases")),
        ("의뢰인 희망 조치", intake.get("client_desired_outcome")),
    ]
    for label, value in mapping:
        if value:
            lines.append(f"{label}: {value}")

    for record in intake.get("case_numbers_and_results") or []:
        lines.append(
            f"[{record.get('case_kind', '사건')}] {record.get('case_number', '-')} — "
            f"{record.get('result_or_status', '-')}"
        )

    for label, key in [
        ("문제 행위", "opponent_problematic_conduct"),
        ("확보 증거", "secured_evidence"),
        ("부족 자료", "missing_materials"),
        ("긴급 검토", "urgent_review_items"),
    ]:
        for item in intake.get(key) or []:
            lines.append(f"{label}: {item}")

    return lines


def _build_legal_pptx(job: dict[str, Any], theme: dict[str, Any]) -> Presentation:
    legal = job.get("legal_scenario") or {}
    overview = legal.get("overview") or {}
    intake = legal.get("dispute_intake") or {}

    matter = (
        intake.get("matter_title")
        or (legal.get("document_header") or {}).get("matter_title")
        or overview.get("topic")
        or _doc_title(job)
    )
    footer_date = _today_label()
    footer_author = job.get("summary_model") or "AI_text_transfer"

    toc: list[tuple[str, str]] = []
    section_specs: list[dict[str, Any]] = []

    def register(number: str, label: str, spec: dict[str, Any]) -> None:
        toc.append((number, label))
        section_specs.append(spec)

    register("01", "면책·검토", {"kind": "bullets", "number": "01", "title": "면책·정확성 검토", "items": [legal.get("disclaimer") or ""] + (legal.get("accuracy_warnings") or [])})

    intake_lines = _intake_lines(intake)
    if intake_lines:
        register("02", "분쟁 접수 카드", {"kind": "bullets", "number": "02", "title": "분쟁 사건 접수 카드", "items": intake_lines})

    overview_lines = []
    if overview.get("topic"):
        overview_lines.append(f"주제: {overview['topic']}")
    if overview.get("consultation_context"):
        overview_lines.append(f"맥락: {overview['consultation_context']}")
    for person in overview.get("participants") or []:
        overview_lines.append(
            f"{person.get('role', '역할')}: {person.get('name_or_description', '미상')}"
        )
    if overview_lines:
        register("03", "사건·상담 개요", {"kind": "bullets", "number": "03", "title": "사건/상담 개요", "items": overview_lines})

    timeline_lines = []
    for row in legal.get("factual_timeline") or []:
        line = f"[{row.get('certainty', 'confirmed')}] {row.get('date_or_period', '-')} — {row.get('description', '')}"
        quote = row.get("evidence_quote", "")
        if quote:
            line += f' (근거: "{quote}")'
        timeline_lines.append(line)
    if timeline_lines:
        register("04", "사실관계 타임라인", {"kind": "bullets", "number": "04", "title": "사실관계 타임라인", "items": timeline_lines})

    fact_lines = []
    for fact in legal.get("confirmed_facts") or []:
        line = fact.get("statement", "")
        quote = fact.get("evidence_quote", "")
        if quote:
            line += f' (근거: "{quote}")'
        fact_lines.append(line)
    if fact_lines:
        register("05", "확인된 사실", {"kind": "bullets", "number": "05", "title": "확인된 사실관계", "items": fact_lines})

    claim_lines = []
    for claim in legal.get("claims_and_positions") or []:
        line = f"{claim.get('party', '-')} — {claim.get('position', '')}"
        quote = claim.get("evidence_quote", "")
        if quote:
            line += f' (근거: "{quote}")'
        claim_lines.append(line)
    if claim_lines:
        register("06", "주장·입장", {"kind": "bullets", "number": "06", "title": "주장·입장", "items": claim_lines})

    disputed_lines = []
    for item in legal.get("disputed_or_unverified") or []:
        disputed_lines.append(f"{item.get('statement', '')} ({item.get('reason', '')})")
    if disputed_lines:
        register("07", "미확인·분쟁", {"kind": "bullets", "number": "07", "title": "미확인·분쟁 사항", "items": disputed_lines})

    issues = legal.get("legal_issues") or []
    if issues:
        register("08", "법적 쟁점", {"kind": "bullets", "number": "08", "title": "법적 쟁점", "items": issues})

    scenarios = legal.get("scenarios") or []
    if scenarios:
        register("09", "가능 시나리오", {"kind": "scenarios", "number": "09", "title": "가능 시나리오 (추측)", "scenarios": scenarios})

    follow_lines = (legal.get("risks_and_cautions") or []) + (legal.get("questions_to_confirm") or [])
    follow_lines += legal.get("follow_up_tasks") or []
    if follow_lines:
        register("10", "리스크·후속", {"kind": "bullets", "number": "10", "title": "리스크·질문·후속 조치", "items": follow_lines})

    summary = job.get("summary") or ""
    if summary:
        register("11", "요약", {"kind": "bullets", "number": "11", "title": "요약", "items": [summary], "quote": None})

    toc.append(("12", "Q&A"))

    presentation = Presentation()
    presentation.slide_width = SLIDE_W
    presentation.slide_height = SLIDE_H

    label = SUMMARY_TYPE_LABELS.get(job.get("summary_type") or "", "보고서")
    _slide_title(
        presentation,
        theme,
        headline=f"{label}",
        subtitle=f"사건명: {matter}",
        footer_left=footer_date,
        footer_right=str(job.get("original_filename") or "AI_text_transfer"),
    )
    _slide_toc(presentation, theme, toc)

    for spec in section_specs:
        kind = spec.get("kind")
        if kind == "bullets":
            _slide_section_bullets(
                presentation,
                theme,
                number=spec["number"],
                title=spec["title"],
                items=spec.get("items") or [],
                quote=spec.get("quote"),
            )
        elif kind == "scenarios":
            _slide_scenario_cards(
                presentation,
                theme,
                number=spec["number"],
                title=spec["title"],
                scenarios=spec.get("scenarios") or [],
            )

    _slide_qa(presentation, theme, "12")
    _slide_thanks(
        presentation,
        theme,
        footer_left=footer_date,
        footer_right=footer_author,
    )
    return presentation


def _build_basic_pptx(job: dict[str, Any], theme: dict[str, Any]) -> Presentation:
    presentation = Presentation()
    presentation.slide_width = SLIDE_W
    presentation.slide_height = SLIDE_H

    footer_date = _today_label()
    footer_author = job.get("summary_model") or "AI_text_transfer"
    label = SUMMARY_TYPE_LABELS.get(job.get("summary_type") or "basic", "요약 보고서")

    toc = [
        ("01", "요약"),
        ("02", "결정사항"),
        ("03", "할 일"),
        ("04", "담당자"),
        ("05", "Q&A"),
    ]

    _slide_title(
        presentation,
        theme,
        headline=label,
        subtitle=f"원본: {job.get('original_filename') or '-'}",
        footer_left=footer_date,
        footer_right=footer_author,
    )
    _slide_toc(presentation, theme, toc)

    summary = job.get("summary") or "요약 결과가 없습니다."
    _slide_section_bullets(presentation, theme, number="01", title="요약", items=[summary])
    _slide_section_bullets(
        presentation,
        theme,
        number="02",
        title="결정사항",
        items=job.get("decisions") or [],
        suffix="",
    )
    _slide_section_bullets(presentation, theme, number="03", title="할 일", items=job.get("tasks") or [])
    _slide_section_bullets(presentation, theme, number="04", title="담당자", items=job.get("assignees") or [])
    _slide_qa(presentation, theme, "05")
    _slide_thanks(presentation, theme, footer_left=footer_date, footer_right=footer_author)
    return presentation


def build_pptx(job: dict[str, Any]) -> Path:
    theme = load_ppt_theme()
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    if job.get("summary_type") == "legal_scenario" and job.get("legal_scenario"):
        presentation = _build_legal_pptx(job, theme)
    else:
        presentation = _build_basic_pptx(job, theme)

    DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = DOCUMENT_DIR / f"{job['job_id']}.pptx"
    presentation.save(str(output_path))
    return output_path
