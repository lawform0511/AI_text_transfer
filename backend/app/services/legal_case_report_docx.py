"""법률 사건 시나리오·전략 보고서 DOCX (고정 4부 형식).

형식 토큰(변경 금지):
- 글꼴: 맑은 고딕 / 본문 10pt
- 색: 부 제목·라벨 #1F3864, 강조 #2E74B5, 보조 #595959
- 부 제목: 굵게 + 하단 남색 선, 각 부는 새 페이지
- 표: 헤더 남색·흰 글자, 라벨열 연청색
- 인용/법문: 좌측 남색 테두리 콜아웃
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE_DIR = Path(__file__).resolve().parents[2]
DOCUMENT_DIR = BASE_DIR / "storage" / "documents"

FONT = "맑은 고딕"
NAVY = RGBColor(0x1F, 0x38, 0x64)
ACCENT = RGBColor(0x2E, 0x74, 0xB5)
GRAY = RGBColor(0x59, 0x59, 0x59)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LABEL_BG = "D6E3F0"
HEADER_BG = "1F3864"


def _set_run_font(run, *, size_pt: float = 10, bold: bool = False, color: RGBColor | None = None) -> None:
    run.font.name = FONT
    run.font.size = Pt(size_pt)
    run.bold = bold
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:eastAsia"), FONT)
    rfonts.set(qn("w:ascii"), FONT)
    rfonts.set(qn("w:hAnsi"), FONT)


def _shade_cell(cell, fill_hex: str) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill_hex)
    shd.set(qn("w:val"), "clear")
    tc_pr.append(shd)


def _set_cell_border(cell, **kwargs) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), kwargs.get("val", "single"))
        element.set(qn("w:sz"), kwargs.get("sz", "4"))
        element.set(qn("w:color"), kwargs.get("color", "1F3864"))
        tc_borders.append(element)
    tc_pr.append(tc_borders)


def _add_bottom_border_paragraph(paragraph) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "18")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), "1F3864")
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def _blank(value: Any, hint: str = "자료에 명시되지 않음") -> str:
    text = str(value or "").strip()
    if not text or text in {"-", "미상"}:
        return f"(공란 — {hint})"
    return text


def _configure_doc(document: Document) -> None:
    style = document.styles["Normal"]
    style.font.name = FONT
    style.font.size = Pt(10)
    style.font.color.rgb = RGBColor(0, 0, 0)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:eastAsia"), FONT)
    pf = style.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1.15
    for section in document.sections:
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)
        section.left_margin = Cm(2.2)
        section.right_margin = Cm(2.2)


def _add_para(
    document: Document,
    text: str,
    *,
    bold: bool = False,
    size: float = 10,
    color: RGBColor | None = None,
    space_before: float = 0,
    space_after: float = 4,
    justify: bool = True,
) -> Any:
    p = document.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    if justify:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = p.add_run(text)
    _set_run_font(run, size_pt=size, bold=bold, color=color)
    return p


def _add_part_title(document: Document, text: str, *, page_break: bool = True) -> None:
    if page_break:
        document.add_page_break()
    p = document.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(10)
    run = p.add_run(text)
    _set_run_font(run, size_pt=14, bold=True, color=NAVY)
    _add_bottom_border_paragraph(p)


def _add_section_heading(document: Document, text: str) -> None:
    _add_para(document, text, bold=True, size=11, color=ACCENT, space_before=12, space_after=6, justify=False)


def _add_bullets(document: Document, items: list[str]) -> None:
    if not items:
        _add_para(document, "(공란 — 해당 항목 없음)", color=GRAY)
        return
    for item in items:
        lines = [ln.strip() for ln in str(item).replace("\r\n", "\n").split("\n") if ln.strip()]
        if not lines:
            continue
        # 첫 줄에 불릿, 이후 줄은 들여쓰기 본문(육하원칙 블록)
        p0 = document.add_paragraph(style=None)
        p0.paragraph_format.left_indent = Cm(0.35)
        p0.paragraph_format.space_before = Pt(6)
        p0.paragraph_format.space_after = Pt(2)
        r0 = p0.add_run(f"• {lines[0]}")
        _set_run_font(r0, size_pt=10, bold=lines[0].startswith("【") or lines[0][:2].endswith("순위") or "순위 —" in lines[0][:12])
        for line in lines[1:]:
            p = document.add_paragraph(style=None)
            p.paragraph_format.left_indent = Cm(0.7)
            p.paragraph_format.space_after = Pt(1)
            run = p.add_run(line)
            _set_run_font(run, size_pt=9.5)


def _add_callout(document: Document, text: str, *, label: str | None = None) -> None:
    table = document.add_table(rows=1, cols=1)
    table.autofit = True
    cell = table.rows[0].cells[0]
    _set_cell_border(cell, sz="24", color="1F3864", val="single")
    # left border thicker via separate left edge — approximate with all navy
    cell.text = ""
    p = cell.paragraphs[0]
    if label:
        run_l = p.add_run(f"{label}\n")
        _set_run_font(run_l, size_pt=9, bold=True, color=NAVY)
    run = p.add_run(text)
    _set_run_font(run, size_pt=9.5, color=GRAY)
    document.add_paragraph().paragraph_format.space_after = Pt(6)


def _add_info_table(document: Document, rows: list[tuple[str, str]]) -> None:
    if not rows:
        _add_para(document, "(공란 — 표 항목 없음)", color=GRAY)
        return
    table = document.add_table(rows=len(rows), cols=2)
    table.style = "Table Grid"
    for idx, (label, value) in enumerate(rows):
        row = table.rows[idx]
        row.cells[0].text = ""
        row.cells[1].text = ""
        p0 = row.cells[0].paragraphs[0]
        r0 = p0.add_run(label)
        _set_run_font(r0, size_pt=9.5, bold=True, color=NAVY)
        _shade_cell(row.cells[0], LABEL_BG)
        p1 = row.cells[1].paragraphs[0]
        r1 = p1.add_run(_blank(value))
        _set_run_font(r1, size_pt=9.5)
        row.cells[0].width = Cm(4.5)
        row.cells[1].width = Cm(11.5)
    document.add_paragraph().paragraph_format.space_after = Pt(6)


def _add_grid_table(document: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = document.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        run = p.add_run(header)
        _set_run_font(run, size_pt=9.5, bold=True, color=WHITE)
        _shade_cell(cell, HEADER_BG)
    for r_idx, row_data in enumerate(rows, start=1):
        for c_idx, value in enumerate(row_data):
            cell = table.rows[r_idx].cells[c_idx]
            cell.text = ""
            p = cell.paragraphs[0]
            run = p.add_run(_blank(value) if c_idx else str(value or ""))
            _set_run_font(run, size_pt=9.5)
            if c_idx == 0:
                _shade_cell(cell, LABEL_BG)
    document.add_paragraph().paragraph_format.space_after = Pt(8)


def _default_disclaimer() -> str:
    return (
        "본 보고서는 제출된 자료만을 기초로 작성된 AI 초안이며, "
        "승소 또는 회수를 보장하지 아니한다. "
        "실제 법적 조치는 담당 변호사의 최종 검토를 거쳐 진행되어야 한다."
    )


def build_legal_case_report_docx(job: dict[str, Any], report: dict[str, Any]) -> Path:
    document = Document()
    _configure_doc(document)

    from app.services.docx_watermark import add_text_watermark, get_watermark_text

    add_text_watermark(
        document,
        get_watermark_text(summary_type="legal_scenario"),
    )

    title = report.get("title") or job.get("original_filename") or "법률 사건 시나리오·전략 보고서"
    subtitle = report.get("subtitle") or ""
    site_line = str(report.get("site_line") or "").strip()
    sources_line = str(report.get("sources_line") or "").strip()
    _add_para(document, title, bold=True, size=16, color=NAVY, space_after=6, justify=False)
    if subtitle:
        _add_para(document, subtitle, size=10, color=GRAY, space_after=4, justify=False)
    if site_line:
        _add_para(document, site_line, size=9.5, color=GRAY, space_after=2, justify=False)
    if sources_line:
        _add_para(document, f"작성기준 자료: {sources_line}", size=9, color=GRAY, space_after=2, justify=False)
    else:
        _add_para(
            document,
            f"원본: {job.get('original_filename') or '-'}  ·  모델: {job.get('summary_model') or '-'}",
            size=9,
            color=GRAY,
            justify=False,
        )

    part1 = report.get("part1") or {}
    _add_part_title(document, "제1부. 사건 시나리오 보고서 (법률적 분석 및 전략)", page_break=False)

    _add_section_heading(document, "1. 사건명")
    _add_para(document, _blank(part1.get("case_name"), "사건명 미상"))

    _add_section_heading(document, "2. 의뢰인 성명 및 지위")
    client_rows = part1.get("client_rows") or []
    _add_info_table(
        document,
        [(str(r.get("label", "")), str(r.get("value", ""))) for r in client_rows]
        or [("성명(상호)", "(공란 — 의뢰인 정보 없음)"), ("법적 지위", "(공란)")],
    )

    _add_section_heading(document, "3. 상대방 성명 및 지위")
    opponent_intro = str(part1.get("opponent_intro") or "").strip()
    if opponent_intro:
        _add_para(document, opponent_intro)
    opponents = part1.get("opponents") or []
    if not opponents:
        _add_para(document, "(공란 — 상대방 정보 없음)", color=GRAY)
    for opp in opponents:
        role = opp.get("role") or "상대방"
        _add_para(document, role, bold=True, size=10, color=NAVY, space_before=8, justify=False)
        rows = opp.get("rows") or []
        _add_info_table(
            document,
            [(str(r.get("label", "")), str(r.get("value", ""))) for r in rows],
        )

    _add_section_heading(document, "4. 관련회사 또는 현장")
    site_rows = part1.get("related_site") or []
    _add_grid_table(
        document,
        ["구분", "내용"],
        [[str(r.get("label", "")), str(r.get("value", ""))] for r in site_rows]
        or [["현장", "(공란 — 현장 정보 없음)"]],
    )

    _add_section_heading(document, "5. 분쟁의 시작점")
    _add_para(document, _blank(part1.get("dispute_start"), "분쟁 시작점 서술 없음"))

    _add_section_heading(document, "6. 분쟁의 핵심원인")
    _add_bullets(document, [str(x) for x in (part1.get("dispute_causes") or []) if str(x).strip()])

    _add_section_heading(document, "7. 진행 중인 민사소송 또는 형사소송")
    lit_rows = part1.get("litigation_status") or []
    default_lit = [
        ("사건번호 및 결과", "자료상 계속 중인 사건 없음 또는 미확인"),
        ("상대방의 문제행위", ""),
        ("확보된 증거", ""),
        ("부족한 자료", ""),
        ("의뢰인이 원하는 최종 조치", ""),
        ("긴급한 검토 사항", ""),
    ]
    mapped = {
        str(r.get("label", "")).strip(): str(r.get("value", ""))
        for r in lit_rows
        if str(r.get("label", "")).strip()
    }
    _add_grid_table(
        document,
        ["항목", "내용"],
        [[label, mapped.get(label) or hint] for label, hint in default_lit],
    )

    part2 = report.get("part2") or {}
    _add_part_title(document, "제2부. 법률적 근거 및 상세 분석 보고서")
    _add_section_heading(document, "Ⅰ. 사실관계 요약")
    _add_para(document, _blank(part2.get("fact_summary"), "사실관계 요약 없음"))

    _add_section_heading(document, "Ⅱ. 법률적 쟁점 및 근거")
    issues = part2.get("issues") or []
    if not issues:
        _add_para(document, "(공란 — 법률 쟁점 없음)", color=GRAY)
    for issue in issues:
        _add_para(
            document,
            str(issue.get("title") or "쟁점"),
            bold=True,
            size=10.5,
            color=NAVY,
            space_before=10,
            justify=False,
        )
        body = str(issue.get("body") or "").strip()
        if body:
            _add_para(document, body)
        citation = str(issue.get("citation") or "").strip()
        citation_title = str(issue.get("citation_title") or "").strip()
        application = str(issue.get("application") or "").strip()
        if citation or citation_title:
            label = citation_title or "근거·법문·판례"
            parts = [p for p in (citation, f"▷ 적용: {application}" if application else "") if p]
            _add_callout(document, "\n".join(parts) or label, label=label)
        elif application:
            _add_para(document, f"▷ 적용: {application}", size=9.5, color=GRAY)

    remedy = part2.get("remedy_table") or []
    if remedy:
        _add_para(document, "구제 경로별 실효성 비교", bold=True, size=10, color=ACCENT, space_before=10, justify=False)
        _add_grid_table(
            document,
            ["경로", "내용", "실효성"],
            [
                [str(r.get("path", "")), str(r.get("content", "")), str(r.get("effectiveness", ""))]
                for r in remedy
            ],
        )

    _add_section_heading(document, "Ⅲ. 권고 전략 (요지)")
    _add_bullets(document, [str(x) for x in (part2.get("strategy_bullets") or []) if str(x).strip()])

    part3 = report.get("part3") or {}
    part3_title = part3.get("title") or "제3부. 증거 확정 및 소송 절차"
    if not str(part3_title).startswith("제3부"):
        part3_title = f"제3부. {part3_title}"
    _add_part_title(document, part3_title)
    intro = str(part3.get("intro") or "").strip()
    if intro:
        _add_para(document, intro)
    for step in part3.get("steps") or []:
        _add_para(
            document,
            str(step.get("title") or "Step"),
            bold=True,
            size=10.5,
            color=NAVY,
            space_before=10,
            justify=False,
        )
        _add_bullets(document, [str(x) for x in (step.get("bullets") or []) if str(x).strip()])
        headers = step.get("grid_headers") or []
        grid_rows = step.get("grid_rows") or []
        if headers and grid_rows:
            _add_grid_table(
                document,
                [str(h) for h in headers],
                [[str(c) for c in row] for row in grid_rows if isinstance(row, list)],
            )
        comment = str(step.get("comment") or "").strip()
        if comment:
            _add_callout(document, comment, label="실무 코멘트")

    choice_table = part3.get("choice_table") or []
    if choice_table:
        _add_para(
            document,
            "선택지 비교",
            bold=True,
            size=10,
            color=ACCENT,
            space_before=10,
            justify=False,
        )
        _add_grid_table(
            document,
            ["선택지", "장점", "단점·위험"],
            [
                [
                    str(r.get("option", "")),
                    str(r.get("pros", "")),
                    str(r.get("cons", "")),
                ]
                for r in choice_table
            ],
        )

    part4 = report.get("part4") or {}
    _add_part_title(document, "제4부. 전략 요약 (실행 순서)")
    steps_table = part4.get("steps_table") or []
    _add_grid_table(
        document,
        ["단계", "조치", "법적 근거", "목적"],
        [
            [
                str(r.get("step", "")),
                str(r.get("action", "")),
                str(r.get("legal_basis", "")),
                str(r.get("purpose", "")),
            ]
            for r in steps_table
        ]
        or [["1", "(공란)", "", ""]],
    )

    _add_section_heading(document, "핵심 한계 및 유의사항")
    _add_bullets(document, [str(x) for x in (part4.get("limitations") or []) if str(x).strip()])

    note = str(part4.get("disclaimer_note") or "").strip() or _default_disclaimer()
    _add_callout(document, note, label="면책")

    DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = DOCUMENT_DIR / f"{job['job_id']}.docx"
    document.save(str(output_path))
    return output_path
