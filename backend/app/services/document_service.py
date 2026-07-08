from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from pptx import Presentation
from pptx.dml.color import RGBColor as PptxRGBColor
from pptx.util import Pt as PptxPt

BASE_DIR = Path(__file__).resolve().parents[2]
DOCUMENT_DIR = BASE_DIR / "storage" / "documents"

# 문서 서식 기준 (사용자 지정)
KOREAN_FONT = "맑은 고딕"
BODY_FONT_SIZE = Pt(12)          # 워드는 pt 단위 (본문 표준 12pt)
BODY_COLOR = RGBColor(0x00, 0x00, 0x00)  # #000
LINE_SPACING = 1.3               # 줄간격 130%

SUMMARY_TYPE_LABELS: dict[str, str] = {
    "basic": "기본 요약",
    "meeting": "회의록",
    "decision": "결정사항/할일 정리",
    "presentation": "발표자료 개요",
    "legal_scenario": "법률 시나리오(추측) 초안",
}


def doc_title(job: dict[str, Any]) -> str:
    summary_type = job.get("summary_type") or "basic"
    label = SUMMARY_TYPE_LABELS.get(summary_type, "요약 문서")
    original = job.get("original_filename") or "음성 파일"
    return f"{label} - {original}"


# 하위 호환: 기존 내부 이름 유지
_doc_title = doc_title


def build_document_text_blocks(job: dict[str, Any]) -> list[tuple[str, bool, bool]]:
    """문서 본문 블록 목록을 만든다. (텍스트, 굵게, 양쪽정렬)

    DOCX·HWPX 등 여러 형식에서 동일한 내용 구조를 재사용한다.
    """
    blocks: list[tuple[str, bool, bool]] = []

    blocks.append((doc_title(job), True, False))
    blocks.append(
        (
            f"원본 파일: {job.get('original_filename') or '-'}    "
            f"생성 모델: {job.get('summary_model') or '-'}",
            False,
            False,
        )
    )

    blocks.append(("요약", True, False))
    blocks.append((job.get("summary") or "요약 결과가 없습니다.", False, False))

    def add_bullets(title: str, items: list[str], empty_text: str) -> None:
        blocks.append((title, True, False))
        if items:
            for item in items:
                blocks.append((f"• {item}", False, False))
        else:
            blocks.append((empty_text, False, False))

    add_bullets("결정사항", job.get("decisions") or [], "결정사항이 없습니다.")
    add_bullets("할 일", job.get("tasks") or [], "할 일이 없습니다.")
    add_bullets("담당자", job.get("assignees") or [], "담당자 정보가 없습니다.")

    dialogue = job.get("dialogue")
    if dialogue:
        blocks.append(("화자별 대화 (AI 추정)", True, False))
        for raw_line in str(dialogue).split("\n"):
            line = raw_line.strip()
            if line:
                blocks.append((line, False, False))

    transcript = job.get("transcript")
    if transcript:
        blocks.append(("전체 텍스트", True, False))
        blocks.append((str(transcript), False, True))

    return blocks


def build_legal_document_text_blocks(job: dict[str, Any]) -> list[tuple[str, bool, bool]]:
    """법률 시나리오 요약 전용 문서 블록."""
    blocks: list[tuple[str, bool, bool]] = []
    legal = job.get("legal_scenario") or {}

    blocks.append((doc_title(job), True, False))
    blocks.append(
        (
            f"원본 파일: {job.get('original_filename') or '-'}    "
            f"생성 모델: {job.get('summary_model') or '-'}",
            False,
            False,
        )
    )

    disclaimer = legal.get("disclaimer") or (
        "본 문서는 AI 생성 초안이며 법률 자문이 아닙니다."
    )
    blocks.append(("【면책】", True, False))
    blocks.append((disclaimer, False, False))

    warnings = legal.get("accuracy_warnings") or []
    if warnings:
        blocks.append(("【정확성 검토 필요】", True, False))
        for warning in warnings:
            blocks.append((f"• {warning}", False, False))

    overview = legal.get("overview") or {}
    header = legal.get("document_header") or {}

    if header.get("matter_title") or header.get("consultation_type"):
        blocks.append(("0. 문서 헤더", True, False))
        blocks.append((f"사건명: {header.get('matter_title') or '-'}", False, False))
        blocks.append((f"상담 유형: {header.get('consultation_type') or '-'}", False, False))
        blocks.append(
            (f"기록 일시(전사 힌트): {header.get('recorded_at_hint') or '-'}", False, False),
        )

    blocks.append(("1. 사건/상담 개요", True, False))
    blocks.append((f"주제: {overview.get('topic') or '-'}", False, False))
    blocks.append(
        (f"맥락: {overview.get('consultation_context') or '-'}", False, False),
    )
    participants = overview.get("participants") or []
    if participants:
        blocks.append(("참여자", True, False))
        for person in participants:
            blocks.append(
                (
                    f"• {person.get('role', '-')} — {person.get('name_or_description', '-')}",
                    False,
                    False,
                )
            )

    timeline = legal.get("factual_timeline") or []
    if timeline:
        blocks.append(("2. 사실관계 타임라인", True, False))
        for row in timeline:
            certainty = row.get("certainty", "confirmed")
            blocks.append(
                (
                    f"• [{certainty}] {row.get('date_or_period', '-')} — {row.get('description', '')}",
                    False,
                    False,
                )
            )
            quote = row.get("evidence_quote", "")
            if quote:
                blocks.append((f'  └ 전사 인용: "{quote}"', False, False))

    blocks.append(("3. 확인된 사실관계 (전사 근거)", True, False))
    facts = legal.get("confirmed_facts") or []
    if facts:
        for fact in facts:
            blocks.append((f"• {fact.get('statement', '')}", False, False))
            quote = fact.get("evidence_quote", "")
            if quote:
                blocks.append((f'  └ 전사 인용: "{quote}"', False, False))
    else:
        blocks.append(("확인된 사실이 없습니다.", False, False))

    claims = legal.get("claims_and_positions") or []
    if claims:
        blocks.append(("4. 주장·입장 (전사 근거)", True, False))
        for claim in claims:
            blocks.append(
                (
                    f"• {claim.get('party', '-')} — {claim.get('position', '')}",
                    False,
                    False,
                )
            )
            quote = claim.get("evidence_quote", "")
            if quote:
                blocks.append((f'  └ 전사 인용: "{quote}"', False, False))

    disputed = legal.get("disputed_or_unverified") or []
    if disputed:
        blocks.append(("5. 미확인·분쟁 사항", True, False))
        for item in disputed:
            blocks.append(
                (
                    f"• {item.get('statement', '')} ({item.get('reason', '')})",
                    False,
                    False,
                )
            )

    blocks.append(("6. 법적 쟁점", True, False))
    issues = legal.get("legal_issues") or []
    if issues:
        for issue in issues:
            blocks.append((f"• {issue}", False, False))
    else:
        blocks.append(("쟁점이 없습니다.", False, False))

    blocks.append(("7. 가능 시나리오 (추측)", True, False))
    scenarios = legal.get("scenarios") or []
    if scenarios:
        for scenario in scenarios:
            sid = scenario.get("id", "?")
            title = scenario.get("title", f"시나리오 {sid}")
            confidence = scenario.get("confidence", "low")
            blocks.append((f"[{sid}] {title} (신뢰도: {confidence})", True, False))
            if scenario.get("premise"):
                blocks.append((f"전제: {scenario['premise']}", False, False))
            if scenario.get("legal_considerations"):
                blocks.append((f"검토 영역: {scenario['legal_considerations']}", False, False))
            if scenario.get("possible_outcome"):
                blocks.append((f"가능 결과: {scenario['possible_outcome']}", False, False))
            if scenario.get("procedural_next_steps"):
                blocks.append((f"절차적 후속: {scenario['procedural_next_steps']}", False, False))
            if scenario.get("risks"):
                blocks.append((f"리스크: {scenario['risks']}", False, False))
            if scenario.get("evidence_basis"):
                blocks.append((f"근거: {scenario['evidence_basis']}", False, False))
    else:
        blocks.append(("가능 시나리오가 없습니다.", False, False))

    def add_section(title: str, items: list[str], empty_text: str) -> None:
        blocks.append((title, True, False))
        if items:
            for item in items:
                blocks.append((f"• {item}", False, False))
        else:
            blocks.append((empty_text, False, False))

    add_section("8. 리스크·주의사항", legal.get("risks_and_cautions") or [], "항목 없음")
    add_section("9. 추가 확인 질문", legal.get("questions_to_confirm") or [], "항목 없음")
    add_section("10. 필요 자료", legal.get("required_documents") or [], "항목 없음")
    add_section("11. 후속 조치 제안", legal.get("follow_up_tasks") or [], "항목 없음")

    blocks.append(("12. 요약", True, False))
    blocks.append((job.get("summary") or "요약 없음", False, False))

    transcript = job.get("transcript")
    if transcript:
        blocks.append(("부록: 전체 전사", True, False))
        blocks.append((str(transcript), False, True))

    return blocks


def _apply_run_style(run) -> None:
    """모든 글자에 동일 서식 적용: 맑은 고딕 / 12pt / 검정."""
    run.font.name = KOREAN_FONT
    run.font.size = BODY_FONT_SIZE
    run.font.color.rgb = BODY_COLOR
    # 한글(동아시아) 글꼴도 맑은 고딕으로 강제 지정
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:eastAsia"), KOREAN_FONT)


def _configure_normal_style(document: Document) -> None:
    style = document.styles["Normal"]
    style.font.name = KOREAN_FONT
    style.font.size = BODY_FONT_SIZE
    style.font.color.rgb = BODY_COLOR
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:eastAsia"), KOREAN_FONT)
    style.paragraph_format.line_spacing = LINE_SPACING


def _add_paragraph(
    document: Document,
    text: str,
    *,
    bold: bool = False,
    justify: bool = False,
    space_before: int = 0,
):
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.line_spacing = LINE_SPACING
    paragraph.paragraph_format.space_before = Pt(space_before)

    if justify:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    run = paragraph.add_run(text)
    run.bold = bold
    _apply_run_style(run)

    return paragraph


def _add_heading(document: Document, text: str):
    return _add_paragraph(document, text, bold=True, space_before=10)


def _add_bullets(document: Document, items: list[str], empty_text: str) -> None:
    if not items:
        _add_paragraph(document, empty_text)
        return

    for item in items:
        _add_paragraph(document, f"• {str(item)}")


def build_docx(job: dict[str, Any]) -> Path:
    document = Document()
    _configure_normal_style(document)

    blocks = (
        build_legal_document_text_blocks(job)
        if job.get("summary_type") == "legal_scenario" and job.get("legal_scenario")
        else build_document_text_blocks(job)
    )

    for index, (text, bold, justify) in enumerate(blocks):
        space_before = 10 if bold and index > 0 else 0
        _add_paragraph(
            document,
            text,
            bold=bold,
            justify=justify,
            space_before=space_before,
        )

    DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = DOCUMENT_DIR / f"{job['job_id']}.docx"
    document.save(str(output_path))

    return output_path


def _style_pptx_paragraph(paragraph, size: int) -> None:
    paragraph.font.size = PptxPt(size)
    paragraph.font.name = KOREAN_FONT
    paragraph.font.color.rgb = PptxRGBColor(0x00, 0x00, 0x00)


def _add_bullet_slide(presentation: Presentation, title: str, items: list[str], empty_text: str) -> None:
    slide = presentation.slides.add_slide(presentation.slide_layouts[1])
    slide.shapes.title.text = title
    _style_pptx_paragraph(slide.shapes.title.text_frame.paragraphs[0], 28)

    body = slide.placeholders[1].text_frame
    body.clear()
    body.word_wrap = True

    if not items:
        body.paragraphs[0].text = empty_text
        _style_pptx_paragraph(body.paragraphs[0], 18)
        return

    for index, item in enumerate(items):
        paragraph = body.paragraphs[0] if index == 0 else body.add_paragraph()
        paragraph.text = str(item)
        _style_pptx_paragraph(paragraph, 18)


def build_pptx(job: dict[str, Any]) -> Path:
    presentation = Presentation()

    title_slide = presentation.slides.add_slide(presentation.slide_layouts[0])
    title_slide.shapes.title.text = _doc_title(job)
    _style_pptx_paragraph(title_slide.shapes.title.text_frame.paragraphs[0], 32)
    title_slide.placeholders[1].text = f"원본 파일: {job.get('original_filename') or '-'}"
    _style_pptx_paragraph(title_slide.placeholders[1].text_frame.paragraphs[0], 16)

    if job.get("summary_type") == "legal_scenario" and job.get("legal_scenario"):
        legal = job["legal_scenario"]
        _add_bullet_slide(
            presentation,
            "면책",
            [legal.get("disclaimer") or "법률 자문이 아닙니다."],
            "",
        )
        warnings = legal.get("accuracy_warnings") or []
        if warnings:
            _add_bullet_slide(presentation, "정확성 검토 필요", warnings, "")

        overview = legal.get("overview") or {}
        overview_lines = [
            f"주제: {overview.get('topic') or '-'}",
            f"맥락: {overview.get('consultation_context') or '-'}",
        ]
        _add_bullet_slide(presentation, "사건/상담 개요", overview_lines, "")

        fact_lines = [
            f"{fact.get('statement', '')} (인용: {fact.get('evidence_quote', '')})"
            for fact in (legal.get("confirmed_facts") or [])
        ]
        _add_bullet_slide(presentation, "확인된 사실", fact_lines, "없음")

        scenario_lines = []
        for scenario in legal.get("scenarios") or []:
            scenario_lines.append(
                f"[{scenario.get('id', '?')}] {scenario.get('title', '')} "
                f"({scenario.get('confidence', 'low')}) — "
                f"{scenario.get('possible_outcome', '')}"
            )
        _add_bullet_slide(presentation, "가능 시나리오 (추측)", scenario_lines, "없음")

        _add_bullet_slide(
            presentation,
            "법적 쟁점",
            legal.get("legal_issues") or [],
            "없음",
        )
        _add_bullet_slide(
            presentation,
            "추가 확인 질문",
            legal.get("questions_to_confirm") or [],
            "없음",
        )
        _add_bullet_slide(
            presentation,
            "후속 조치",
            legal.get("follow_up_tasks") or [],
            "없음",
        )
    else:
        summary_slide = presentation.slides.add_slide(presentation.slide_layouts[1])
        summary_slide.shapes.title.text = "요약"
        _style_pptx_paragraph(summary_slide.shapes.title.text_frame.paragraphs[0], 28)
        summary_body = summary_slide.placeholders[1].text_frame
        summary_body.word_wrap = True
        summary_body.paragraphs[0].text = job.get("summary") or "요약 결과가 없습니다."
        _style_pptx_paragraph(summary_body.paragraphs[0], 16)

        _add_bullet_slide(presentation, "결정사항", job.get("decisions") or [], "결정사항이 없습니다.")
        _add_bullet_slide(presentation, "할 일", job.get("tasks") or [], "할 일이 없습니다.")
        _add_bullet_slide(presentation, "담당자", job.get("assignees") or [], "담당자 정보가 없습니다.")

    DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = DOCUMENT_DIR / f"{job['job_id']}.pptx"
    presentation.save(str(output_path))

    return output_path


def build_document(job: dict[str, Any], doc_format: str) -> Path:
    if doc_format == "docx":
        return build_docx(job)
    if doc_format == "pptx":
        return build_pptx(job)
    raise ValueError(f"Unsupported document format: {doc_format}")


def build_download_filename(job: dict[str, Any], doc_format: str) -> str:
    original = job.get("original_filename") or "result"
    stem = Path(original).stem or "result"
    return f"{stem}.{doc_format}"
