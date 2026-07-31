from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from app.services.pptx_service import build_pptx as build_pptx_deck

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


def _ensure_sentence(text: str) -> str:
    """짧은 항목도 문장형으로 마무리."""
    cleaned = str(text).strip()
    if not cleaned:
        return ""
    if cleaned.endswith((".", "。", "!", "?", "」", "…")):
        return cleaned
    return f"{cleaned}."


def _format_prose_items(items: list[str], empty_text: str) -> list[str]:
    """항목별 문장 단락 목록."""
    lines = [_ensure_sentence(item) for item in items if str(item).strip()]
    return lines or [empty_text]


def _should_include_transcript_appendix(job: dict[str, Any]) -> bool:
    """업로드 원본 문서가 있는 경우 전사/추출 전문 부록은 생략."""
    if job.get("source_type") in {"document_upload", "batch_upload"}:
        return False
    return bool(job.get("transcript"))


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
    blocks.append((_ensure_sentence(job.get("summary") or "요약 결과가 없습니다."), False, False))

    def add_prose_section(title: str, items: list[str], empty_text: str) -> None:
        blocks.append((title, True, False))
        for line in _format_prose_items(items, empty_text):
            blocks.append((line, False, False))

    add_prose_section("결정사항", job.get("decisions") or [], "결정사항이 없습니다.")
    add_prose_section("할 일", job.get("tasks") or [], "할 일이 없습니다.")
    add_prose_section("담당자", job.get("assignees") or [], "담당자 정보가 없습니다.")

    dialogue = job.get("dialogue")
    if dialogue:
        blocks.append(("화자별 대화 (AI가 추정)", True, False))
        for raw_line in str(dialogue).split("\n"):
            line = raw_line.strip()
            if line:
                blocks.append((_ensure_sentence(line), False, False))

    if _should_include_transcript_appendix(job):
        blocks.append(("전체 텍스트", True, False))
        blocks.append((str(job.get("transcript")), False, True))

    return blocks


def _dispute_intake_has_content_for_doc(intake: dict[str, Any]) -> bool:
    if intake.get("matter_title"):
        return True
    for field in (
        "client_name_and_status",
        "opponent_name_and_status",
        "related_company_or_site",
        "dispute_start_timing",
        "dispute_core_cause",
        "ongoing_civil_or_criminal_cases",
        "client_desired_outcome",
    ):
        if intake.get(field):
            return True
    for field in (
        "case_numbers_and_results",
        "opponent_problematic_conduct",
        "secured_evidence",
        "missing_materials",
        "urgent_review_items",
    ):
        if intake.get(field):
            return True
    return False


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
    blocks.append((_ensure_sentence(disclaimer), False, False))

    warnings = legal.get("accuracy_warnings") or []
    if warnings:
        blocks.append(("【정확성 검토 필요】", True, False))
        for warning in _format_prose_items(warnings, ""):
            blocks.append((warning, False, False))

    overview = legal.get("overview") or {}
    header = legal.get("document_header") or {}
    intake = legal.get("dispute_intake") or {}

    if _dispute_intake_has_content_for_doc(intake):
        blocks.append(("0. 분쟁 사건 접수 카드", True, False))
        intake_fields = [
            ("사건명", intake.get("matter_title")),
            ("의뢰인 성명 및 지위", intake.get("client_name_and_status")),
            ("상대방 성명 및 지위", intake.get("opponent_name_and_status")),
            ("관련 회사 또는 현장", intake.get("related_company_or_site")),
            ("분쟁의 시작 시점", intake.get("dispute_start_timing")),
            ("분쟁의 핵심 원인", intake.get("dispute_core_cause")),
            (
                "현재 진행 중인 민사소송 또는 형사사건",
                intake.get("ongoing_civil_or_criminal_cases"),
            ),
            ("고객이 원하는 최종 조치", intake.get("client_desired_outcome")),
        ]
        for label, value in intake_fields:
            if value:
                blocks.append((_ensure_sentence(f"{label}은(는) {value}"), False, False))

        case_records = intake.get("case_numbers_and_results") or []
        if case_records:
            blocks.append(("각 사건의 사건번호 및 결과", True, False))
            for record in case_records:
                blocks.append(
                    (
                        _ensure_sentence(
                            f"{record.get('case_kind', '사건')} "
                            f"{record.get('case_number', '번호 미상')}의 "
                            f"결과 또는 진행 상태는 {record.get('result_or_status', '확인 필요')}로 "
                            f"파악된다"
                        ),
                        False,
                        False,
                    )
                )

        for label, key in [
            ("상대방의 문제 행위", "opponent_problematic_conduct"),
            ("확보된 증거", "secured_evidence"),
            ("아직 부족한 자료", "missing_materials"),
            ("긴급하게 검토해야 할 사항", "urgent_review_items"),
        ]:
            items = intake.get(key) or []
            if items:
                blocks.append((label, True, False))
                for line in _format_prose_items(items, ""):
                    blocks.append((line, False, False))

    if header.get("matter_title") or header.get("consultation_type"):
        blocks.append(("1. 문서 헤더", True, False))
        if header.get("matter_title"):
            blocks.append(
                (_ensure_sentence(f"사건명은 {header.get('matter_title')}"), False, False)
            )
        if header.get("consultation_type"):
            blocks.append(
                (
                    _ensure_sentence(
                        f"자료 유형은 {header.get('consultation_type')}로 분류된다"
                    ),
                    False,
                    False,
                )
            )
        if header.get("recorded_at_hint"):
            blocks.append(
                (
                    _ensure_sentence(
                        f"기록 일시 관련 정보는 {header.get('recorded_at_hint')}로 확인된다"
                    ),
                    False,
                    False,
                )
            )

    blocks.append(("2. 사건/상담 개요", True, False))
    if overview.get("topic"):
        blocks.append((_ensure_sentence(f"본 건의 주제는 {overview.get('topic')}"), False, False))
    if overview.get("consultation_context"):
        blocks.append(
            (
                _ensure_sentence(
                    f"사건·상담의 맥락은 다음과 같다. {overview.get('consultation_context')}"
                ),
                False,
                False,
            )
        )
    participants = overview.get("participants") or []
    if participants:
        blocks.append(("참여자", True, False))
        for person in participants:
            role = person.get("role", "역할 미상")
            name = person.get("name_or_description", "명칭 미상")
            blocks.append(
                (_ensure_sentence(f"{role}은(는) {name}으로 파악된다"), False, False)
            )

    timeline = legal.get("factual_timeline") or []
    if timeline:
        blocks.append(("3. 사실관계 타임라인", True, False))
        for row in timeline:
            certainty = row.get("certainty", "confirmed")
            certainty_label = {
                "confirmed": "확인된 사실로",
                "alleged": "당사자 주장으로",
                "inferred": "맥락상 추정되는 바로",
            }.get(certainty, "관련하여")
            period = row.get("date_or_period", "시점 미상")
            description = row.get("description", "")
            sentence = f"{period}경, {certainty_label} {description}"
            quote = row.get("evidence_quote", "")
            if quote:
                sentence = f'{sentence} (근거: "{quote}")'
            blocks.append((_ensure_sentence(sentence), False, False))

    blocks.append(("4. 확인된 사실관계 (근거)", True, False))
    facts = legal.get("confirmed_facts") or []
    if facts:
        for fact in facts:
            statement = fact.get("statement", "")
            quote = fact.get("evidence_quote", "")
            if quote:
                sentence = f'{statement} (근거: "{quote}")'
            else:
                sentence = statement
            blocks.append((_ensure_sentence(sentence), False, False))
    else:
        blocks.append(("확인된 사실이 없습니다.", False, False))

    claims = legal.get("claims_and_positions") or []
    if claims:
        blocks.append(("5. 주장·입장 (근거)", True, False))
        for claim in claims:
            party = claim.get("party", "당사자 미상")
            position = claim.get("position", "")
            quote = claim.get("evidence_quote", "")
            note = claim.get("note", "")
            sentence = f"{party}은(는) {position}"
            if note:
                sentence = f"{sentence} ({note})"
            if quote:
                sentence = f'{sentence} (근거: "{quote}")'
            blocks.append((_ensure_sentence(sentence), False, False))

    disputed = legal.get("disputed_or_unverified") or []
    if disputed:
        blocks.append(("6. 미확인·분쟁 사항", True, False))
        for item in disputed:
            statement = item.get("statement", "")
            reason = item.get("reason", "")
            if reason:
                sentence = f"{statement} 다만, {reason}"
            else:
                sentence = statement
            blocks.append((_ensure_sentence(sentence), False, False))

    blocks.append(("7. 법적 쟁점", True, False))
    issues = legal.get("legal_issues") or []
    if issues:
        for issue in _format_prose_items(issues, ""):
            blocks.append((issue, False, False))
    else:
        blocks.append(("쟁점이 없습니다.", False, False))

    blocks.append(("8. 가능 시나리오 (추측)", True, False))
    scenarios = legal.get("scenarios") or []
    if scenarios:
        for scenario in scenarios:
            sid = scenario.get("id", "?")
            title = scenario.get("title", f"시나리오 {sid}")
            confidence = scenario.get("confidence", "low")
            blocks.append((f"[{sid}] {title} (신뢰도: {confidence})", True, False))
            if scenario.get("premise"):
                blocks.append((_ensure_sentence(scenario["premise"]), False, False))
            if scenario.get("legal_considerations"):
                blocks.append(
                    (
                        _ensure_sentence(
                            f"검토가 필요한 법률적 쟁점은 {scenario['legal_considerations']}"
                        ),
                        False,
                        False,
                    )
                )
            if scenario.get("possible_outcome"):
                blocks.append(
                    (
                        _ensure_sentence(
                            f"가능한 전개는 {scenario['possible_outcome']}"
                        ),
                        False,
                        False,
                    )
                )
            if scenario.get("procedural_next_steps"):
                blocks.append(
                    (
                        _ensure_sentence(
                            f"절차적 후속 조치는 {scenario['procedural_next_steps']}"
                        ),
                        False,
                        False,
                    )
                )
            if scenario.get("risks"):
                blocks.append(
                    (_ensure_sentence(f"관련 리스크는 {scenario['risks']}"), False, False)
                )
            if scenario.get("evidence_basis"):
                blocks.append(
                    (
                        _ensure_sentence(
                            f"본 시나리오의 근거는 {scenario['evidence_basis']}"
                        ),
                        False,
                        False,
                    )
                )
    else:
        blocks.append(("가능 시나리오가 없습니다.", False, False))

    def add_prose_section(title: str, items: list[str], empty_text: str) -> None:
        blocks.append((title, True, False))
        for line in _format_prose_items(items, empty_text):
            blocks.append((line, False, False))

    add_prose_section("9. 리스크·주의사항", legal.get("risks_and_cautions") or [], "항목 없음")
    add_prose_section("10. 추가 확인 질문", legal.get("questions_to_confirm") or [], "항목 없음")
    add_prose_section("11. 필요 자료", legal.get("required_documents") or [], "항목 없음")
    add_prose_section("12. 후속 조치 제안", legal.get("follow_up_tasks") or [], "항목 없음")

    blocks.append(("13. 요약", True, False))
    blocks.append((_ensure_sentence(job.get("summary") or "요약 없음"), False, False))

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
    # 법률 시나리오 → 고정 4부 전문 보고서 DOCX
    if job.get("summary_type") == "legal_scenario" and job.get("legal_scenario"):
        from app.services.legal_case_report_docx import build_legal_case_report_docx
        from app.services.legal_case_report_mapper import normalize_case_report

        legal = job.get("legal_scenario") or {}
        report = legal.get("case_report")
        if not isinstance(report, dict) or not report.get("part1"):
            report = normalize_case_report(report, legal=legal)
        return build_legal_case_report_docx(job, report)

    document = Document()
    _configure_normal_style(document)

    from app.services.docx_watermark import add_text_watermark, get_watermark_text

    add_text_watermark(
        document,
        get_watermark_text(summary_type=str(job.get("summary_type") or "")),
    )

    blocks = build_document_text_blocks(job)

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


def build_pptx(job: dict[str, Any]) -> Path:
    return build_pptx_deck(job)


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
