import copy
import logging
import os
from pathlib import Path
from typing import Any

from hwpx.document import HwpxDocument

from app.services.document_service import (
    DOCUMENT_DIR,
    KOREAN_FONT,
    build_document,
    build_document_text_blocks,
    build_legal_document_text_blocks,
)

# hwpx 라이브러리가 출력하는 fallback 경고 로그를 잠재운다.
logging.getLogger("hwpx").setLevel(logging.ERROR)

FONT_SIZE = 12
BODY_COLOR = "#000000"
LINE_SPACING = 130  # 줄간격 130%

# header.xml의 글꼴 정의(fontface) 네임스페이스
_HH = "{http://www.hancom.co.kr/hwpml/2011/head}"

_security_module_registered = False


def _register_font_face(document: HwpxDocument, face: str) -> None:
    """header.xml의 모든 언어별 글꼴 그룹에 새 글꼴을 등록한다.

    python-hwpx는 이미 존재하는 글꼴만 charPr에 연결해준다.
    맑은 고딕처럼 기본에 없는 글꼴은 fontface에 직접 추가해야
    ensure_run_style(font=...)이 인식한다.

    한/글 호환성을 위해, 요소를 새로 만들지 않고 이미 있는 글꼴 요소를
    통째로 복제한 뒤 id와 face만 바꾼다. (구조/네임스페이스/속성을 그대로 유지)
    """
    header = document._root._headers[0]

    if header.font_ref_for_face(face) is not None:
        return

    fontfaces = header.element.findall(f".//{_HH}fontface")
    if not fontfaces:
        return

    existing = fontfaces[0].findall(f"{_HH}font")
    new_id = str(max((int(f.get("id", "0")) for f in existing), default=-1) + 1)

    for group in fontfaces:
        fonts = group.findall(f"{_HH}font")
        if not fonts:
            continue
        clone = copy.deepcopy(fonts[0])
        clone.set("id", new_id)
        clone.set("face", face)
        clone.set("isEmbedded", "0")
        group.append(clone)
        group.set("fontCnt", str(len(group.findall(f"{_HH}font"))))

    header.mark_dirty()


def build_hwpx(job: dict[str, Any]) -> Path:
    document = HwpxDocument.new()
    _register_font_face(document, KOREAN_FONT)

    base_style = document.ensure_run_style(font=KOREAN_FONT, size=FONT_SIZE, color=BODY_COLOR)
    bold_style = document.ensure_run_style(
        font=KOREAN_FONT, size=FONT_SIZE, color=BODY_COLOR, bold=True
    )

    blocks = (
        build_legal_document_text_blocks(job)
        if job.get("summary_type") == "legal_scenario" and job.get("legal_scenario")
        else build_document_text_blocks(job)
    )

    for index, (text, is_bold, justify) in enumerate(blocks):
        document.add_paragraph(
            text,
            char_pr_id_ref=(bold_style if is_bold else base_style),
        )
        document.set_paragraph_format(
            paragraph_index=index,
            alignment="JUSTIFY" if justify else None,
            line_spacing_percent=LINE_SPACING,
        )

    DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = DOCUMENT_DIR / f"{job['job_id']}.hwpx"
    document.save_to_path(str(output_path))

    return output_path


def _ensure_hwp_security_module() -> None:
    """한글 자동화 보안 모듈(FilePathCheckerModule)을 레지스트리에 등록한다.

    pyhwpx가 번들한 DLL 경로를 HKCU에 등록하면, 한글이 파일 접근 시
    띄우는 보안 팝업을 자동 승인해 자동화가 멈추지 않는다. (Windows 전용)
    프로세스당 한 번만 등록한다. 실패해도 변환은 그대로 시도한다.
    """
    global _security_module_registered
    if _security_module_registered:
        return

    try:
        import winreg

        import pyhwpx

        dll = os.path.join(os.path.dirname(pyhwpx.__file__), "FilePathCheckerModule.dll")
        if not os.path.exists(dll):
            return
        key = winreg.CreateKey(
            winreg.HKEY_CURRENT_USER, r"Software\HNC\HwpAutomation\Modules"
        )
        try:
            winreg.SetValueEx(key, "FilePathCheckerModule", 0, winreg.REG_SZ, dll)
        finally:
            winreg.CloseKey(key)
        _security_module_registered = True
    except Exception:
        pass


def build_hwp(job: dict[str, Any]) -> Path:
    """DOCX를 만든 뒤 한컴오피스(한글) 자동화로 .hwp로 변환한다.

    한글 프로그램과 pyhwpx가 설치된 Windows에서만 동작한다.
    (구 HWP 바이너리 포맷은 폐쇄 규격이라 한글 없이는 생성이 불가능하다.)

    HWPX가 아니라 DOCX(OOXML)를 원본으로 쓰는 이유:
    구버전 한글은 HWPX(OWPML) 가져오기 필터가 없어 .hwpx를 텍스트로 열어버린다.
    반면 DOCX(OOXML)는 폭넓게 지원하므로, DOCX로 열어 .hwp로 저장하면
    한글 버전에 상관없이 안정적으로 변환된다.
    """
    docx_path = build_document(job, "docx")
    _ensure_hwp_security_module()

    try:
        from pyhwpx import Hwp
    except ImportError as error:
        raise RuntimeError(
            "HWP 변환은 한컴오피스(한글)와 pyhwpx가 설치된 Windows에서만 가능합니다. "
            "대신 DOCX 형식을 사용하세요."
        ) from error

    output_path = DOCUMENT_DIR / f"{job['job_id']}.hwp"
    hwp = None

    try:
        hwp = Hwp(new=True, visible=False, register_module=True)
        hwp.open(str(docx_path), "OOXML", "")
        hwp.save_as(str(output_path), format="HWP")
    except Exception as error:
        raise RuntimeError(
            f"HWP 변환에 실패했습니다. 한글 프로그램 설치를 확인하세요: {error}"
        ) from error
    finally:
        if hwp is not None:
            try:
                hwp.quit()
            except Exception:
                pass

    return output_path
