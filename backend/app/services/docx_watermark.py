"""DOCX 대각선 텍스트 워터마크 (헤더 VML).

Word에서 페이지 배경처럼 보이도록 섹션 헤더에 shape를 넣는다.
LibreOffice 등에서는 표시가 약하거나 다를 수 있다.
"""

from __future__ import annotations

import os

from docx import Document
from docx.oxml import parse_xml


NSMAP = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "v": "urn:schemas-microsoft-com:vml",
    "o": "urn:schemas-microsoft-com:office:office",
}


def get_watermark_text(*, summary_type: str | None = None) -> str:
    """환경변수 DOCX_WATERMARK_TEXT 우선. 비우면 기본 문구. 'off'면 비활성."""
    raw = os.getenv("DOCX_WATERMARK_TEXT", "").strip()
    if raw.lower() in {"off", "0", "false", "none"}:
        return ""
    if raw:
        return raw
    if summary_type == "legal_scenario":
        return "본 문서는 AI수집 자료이며 법률문서로 사용할 수 없습니다."
    return "AI 초안"


def _xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _watermark_paragraph_xml(text: str):
    safe = _xml_escape(text)
    xml = f"""
    <w:p xmlns:w="{NSMAP['w']}" xmlns:v="{NSMAP['v']}" xmlns:o="{NSMAP['o']}">
      <w:r>
        <w:pict>
          <v:shape id="AITextTransferWatermark" o:spid="_x0000_s1025" type="#_x0000_t136"
            style="position:absolute;margin-left:0;margin-top:0;width:600pt;height:150pt;rotation:315;z-index:-251658240;mso-position-horizontal:center;mso-position-horizontal-relative:margin;mso-position-vertical:center;mso-position-vertical-relative:margin;"
            fillcolor="#B0B0B0" stroked="f">
            <v:fill opacity=".25"/>
            <v:textpath style='font-family:"맑은 고딕";font-size:2.5pt;font-style:normal;font-weight:normal' string="{safe}"/>
            <v:path textpathok="t"/>
          </v:shape>
        </w:pict>
      </w:r>
    </w:p>
    """
    return parse_xml(xml)


def add_text_watermark(document: Document, text: str) -> None:
    """모든 섹션 헤더에 대각선 워터마크를 추가한다."""
    text = (text or "").strip()
    if not text:
        return

    for section in document.sections:
        header = section.header
        header.is_linked_to_previous = False
        if not header.paragraphs:
            header.add_paragraph()
        header._element.append(_watermark_paragraph_xml(text))
