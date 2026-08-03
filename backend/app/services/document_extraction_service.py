"""PDF·DOCX 문서에서 텍스트 추출."""

from __future__ import annotations

import io
import os
import shutil
from pathlib import Path
from typing import Any

from docx import Document

from app.services.openai_ocr_service import ocr_pdf_page

SUPPORTED_DOCUMENT_FORMATS: dict[str, str] = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}

MAX_DOCUMENT_FILES = 10
PDF_OCR_DPI = 200
PDF_OCR_ZOOM = PDF_OCR_DPI / 72.0
MIN_OCR_TEXT_LEN = 8
_LAST_OPENAI_OCR_ERROR: str | None = None

_WINDOWS_TESSERACT_PATHS = (
    Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
    Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
)

_BASE_DIR = Path(__file__).resolve().parents[2]
_PROJECT_TESSDATA = _BASE_DIR / "storage" / "tessdata"


def _resolve_tesseract_cmd() -> str | None:
    env_cmd = os.getenv("TESSERACT_CMD", "").strip()
    if env_cmd and Path(env_cmd).exists():
        return env_cmd

    which_cmd = shutil.which("tesseract")
    if which_cmd:
        return which_cmd

    for candidate in _WINDOWS_TESSERACT_PATHS:
        if candidate.exists():
            return str(candidate)

    return None


def _configure_pytesseract() -> str | None:
    try:
        import pytesseract
    except ImportError:
        return None

    cmd = _resolve_tesseract_cmd()
    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd
    return cmd


def _resolve_tessdata_dir(tesseract_cmd: str) -> Path | None:
    env_dir = os.getenv("TESSDATA_PREFIX", "").strip()
    if env_dir:
        candidate = Path(env_dir)
        if candidate.exists():
            return candidate

    if _PROJECT_TESSDATA.exists() and (_PROJECT_TESSDATA / "kor.traineddata").exists():
        return _PROJECT_TESSDATA

    system_dir = Path(tesseract_cmd).resolve().parent / "tessdata"
    if system_dir.exists():
        return system_dir

    return None


def _ocr_language(tessdata_dir: Path) -> str:
    if (tessdata_dir / "kor.traineddata").exists():
        if (tessdata_dir / "eng.traineddata").exists():
            return "kor+eng"
        return "kor"
    return "eng"


def _pdf_page_text_layer(page: Any) -> str:
    text = page.get_text("text")
    if isinstance(text, str):
        stripped = text.strip()
        if stripped:
            return stripped

    blocks = page.get_text("blocks")
    if isinstance(blocks, list):
        parts: list[str] = []
        for block in blocks:
            if isinstance(block, (list, tuple)) and len(block) >= 5:
                block_text = str(block[4]).strip()
                if block_text:
                    parts.append(block_text)
        if parts:
            return "\n".join(parts)

    return ""


def _pdf_page_ocr_pymupdf(page: Any, *, tesseract_cmd: str) -> str:
    tessdata_dir = _resolve_tessdata_dir(tesseract_cmd)
    if not tessdata_dir:
        return ""

    lang = _ocr_language(tessdata_dir)
    try:
        textpage = page.get_textpage_ocr(
            language=lang,
            dpi=PDF_OCR_DPI,
            full=True,
            tessdata=str(tessdata_dir),
        )
        extracted = page.get_text(textpage=textpage)
        return extracted.strip() if isinstance(extracted, str) else ""
    except Exception:
        return ""


def _ocr_install_hint() -> str:
    if os.name == "nt":
        return (
            "OCR을 위해 Tesseract 설치가 필요합니다.\n"
            "Windows: `winget install -e --id UB-Mannheim.TesseractOCR`\n"
            "한국어 데이터: `powershell -ExecutionPolicy Bypass -File scripts\\install-tesseract-kor.ps1`\n"
            "설치 후 백엔드 서버를 재시작하고 다시 시도하세요."
        )

    return (
        "로컬 Linux: `sudo apt-get install -y tesseract-ocr`\n"
        "Render: OPENAI_API_KEY가 설정되어 있으면 Vision OCR을 자동 사용합니다."
    )


def _pdf_page_ocr_openai(page: Any) -> str:
    """성공 시 텍스트, 실패 시 빈 문자열. 마지막 오류는 _LAST_OPENAI_OCR_ERROR에 남긴다."""
    global _LAST_OPENAI_OCR_ERROR
    try:
        return ocr_pdf_page(page, zoom=PDF_OCR_ZOOM)
    except Exception as error:
        _LAST_OPENAI_OCR_ERROR = str(error)
        return ""


def _pdf_page_ocr_pytesseract(page: Any, *, tesseract_cmd: str) -> str:
    try:
        import fitz
        import pytesseract
        from PIL import Image
    except ImportError:
        return ""

    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    tessdata_dir = _resolve_tessdata_dir(tesseract_cmd)
    if not tessdata_dir:
        return ""

    lang = _ocr_language(tessdata_dir)

    matrix = fitz.Matrix(PDF_OCR_ZOOM, PDF_OCR_ZOOM)
    pixmap = page.get_pixmap(matrix=matrix, alpha=False)
    image = Image.open(io.BytesIO(pixmap.tobytes("png")))

    config = f'--tessdata-dir "{tessdata_dir}"'
    try:
        return pytesseract.image_to_string(image, lang=lang, config=config).strip()
    except Exception:
        try:
            return pytesseract.image_to_string(image, lang="eng", config=config).strip()
        except Exception:
            return ""


def _extract_pdf(path: Path) -> str:
    try:
        import fitz
    except ImportError as error:
        raise RuntimeError(
            "PDF 추출 라이브러리(pymupdf)가 설치되지 않았습니다. "
            "backend 폴더에서 가상환경 Python으로 설치하세요: "
            "`.venv\\Scripts\\python -m pip install -r requirements.txt`"
        ) from error

    global _LAST_OPENAI_OCR_ERROR
    _LAST_OPENAI_OCR_ERROR = None
    tesseract_cmd = _configure_pytesseract()
    parts: list[str] = []

    with fitz.open(path) as document:
        if document.page_count == 0:
            raise ValueError("PDF에 페이지가 없습니다.")

        for page_number, page in enumerate(document, start=1):
            layer_text = _pdf_page_text_layer(page)
            if len(layer_text) >= MIN_OCR_TEXT_LEN:
                parts.append(f"[p.{page_number}]\n{layer_text}")
                continue

            ocr_text = ""
            ocr_tag = "[OCR]"

            if tesseract_cmd:
                ocr_text = _pdf_page_ocr_pymupdf(page, tesseract_cmd=tesseract_cmd)
                if len(ocr_text) < MIN_OCR_TEXT_LEN:
                    ocr_text = _pdf_page_ocr_pytesseract(page, tesseract_cmd=tesseract_cmd)

            if len(ocr_text) < MIN_OCR_TEXT_LEN:
                openai_text = _pdf_page_ocr_openai(page)
                if len(openai_text) >= MIN_OCR_TEXT_LEN:
                    ocr_text = openai_text
                    ocr_tag = "[OCR-AI]"

            if len(ocr_text) >= MIN_OCR_TEXT_LEN:
                parts.append(f"[p.{page_number}]{ocr_tag}\n{ocr_text}")

    if parts:
        return "\n\n".join(parts)

    openai_hint = ""
    if _LAST_OPENAI_OCR_ERROR:
        openai_hint = f"\nOpenAI Vision OCR 오류: {_LAST_OPENAI_OCR_ERROR}"

    if not tesseract_cmd:
        raise ValueError(
            "PDF에서 텍스트를 추출하지 못했습니다. 스캔본(이미지) PDF로 보입니다.\n"
            "Render: **ai-text-transfer-api** 서비스 Environment에 "
            "OPENAI_API_KEY가 들어 있는지 확인하세요 (web이 아님). "
            "키를 바꾼 뒤 api를 Manual Deploy 하세요."
            f"{openai_hint}\n"
            f"{_ocr_install_hint()}"
        )

    raise ValueError(
        "PDF에서 텍스트를 추출하지 못했습니다. "
        "스캔 품질이 낮거나 손상된 PDF일 수 있습니다. "
        "원본 해상도를 높이거나 다른 형식(DOCX 등)으로 다시 시도하세요."
        f"{openai_hint}"
    )


def _extract_docx(path: Path) -> str:
    document = Document(path)
    parts: list[str] = []

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            parts.append(text)

    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))

    if not parts:
        raise ValueError("DOCX에서 읽을 수 있는 텍스트가 없습니다.")

    return "\n".join(parts)


def extract_document_text(file_path: str, extension: str) -> str:
    path = Path(file_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"문서 파일을 찾을 수 없습니다: {path}")

    normalized = extension.lower()
    if normalized == ".pdf":
        return _extract_pdf(path)
    if normalized == ".docx":
        return _extract_docx(path)

    supported = ", ".join(sorted(fmt.lstrip(".") for fmt in SUPPORTED_DOCUMENT_FORMATS))
    raise ValueError(
        f"지원하지 않는 문서 형식입니다: {normalized or '알 수 없음'}. "
        f"지원 형식: {supported}"
    )


def extract_documents_bundle(files: list[dict[str, Any]]) -> str:
    if not files:
        raise ValueError("추출할 문서가 없습니다.")

    total = len(files)
    sections: list[str] = []

    for index, file_entry in enumerate(files, start=1):
        original_filename = str(file_entry.get("original_filename", "문서")).strip()
        storage_path = str(file_entry.get("storage_path", "")).strip()
        extension = str(file_entry.get("extension", "")).strip()

        if not storage_path:
            raise ValueError(f"문서 경로가 없습니다: {original_filename}")

        header = f"===== 문서 {index}/{total}: {original_filename} ====="
        body = extract_document_text(storage_path, extension)
        sections.append(f"{header}\n{body}")

    combined = "\n\n".join(sections).strip()
    if not combined:
        raise ValueError("문서에서 추출된 텍스트가 없습니다.")

    return combined
