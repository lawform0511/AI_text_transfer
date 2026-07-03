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


def _add_dialogue(document: Document, dialogue: str) -> None:
    """화자별로 정확히 구분해 표시한다.

    '화자 1: 내용' 형태의 각 줄을 '화자 라벨(굵게) + 내용'으로 나눠 문단화한다.
    """
    for raw_line in str(dialogue).split("\n"):
        line = raw_line.strip()
        if not line:
            continue

        if ": " in line:
            speaker, spoken = line.split(": ", 1)
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.line_spacing = LINE_SPACING
            paragraph.paragraph_format.space_before = Pt(4)

            speaker_run = paragraph.add_run(f"{speaker}: ")
            speaker_run.bold = True
            _apply_run_style(speaker_run)

            text_run = paragraph.add_run(spoken)
            _apply_run_style(text_run)
        else:
            _add_paragraph(document, line)


def build_docx(job: dict[str, Any]) -> Path:
    document = Document()
    _configure_normal_style(document)

    _add_paragraph(document, _doc_title(job), bold=True)
    _add_paragraph(
        document,
        f"원본 파일: {job.get('original_filename') or '-'}    "
        f"생성 모델: {job.get('summary_model') or '-'}",
    )

    _add_heading(document, "요약")
    _add_paragraph(document, job.get("summary") or "요약 결과가 없습니다.")

    _add_heading(document, "결정사항")
    _add_bullets(document, job.get("decisions") or [], "결정사항이 없습니다.")

    _add_heading(document, "할 일")
    _add_bullets(document, job.get("tasks") or [], "할 일이 없습니다.")

    _add_heading(document, "담당자")
    _add_bullets(document, job.get("assignees") or [], "담당자 정보가 없습니다.")

    dialogue = job.get("dialogue")
    if dialogue:
        _add_heading(document, "화자별 대화 (AI 추정)")
        _add_dialogue(document, dialogue)

    transcript = job.get("transcript")
    if transcript:
        _add_heading(document, "전체 텍스트")
        # 전체 텍스트는 양쪽 정렬
        _add_paragraph(document, str(transcript), justify=True)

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
