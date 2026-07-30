"""OpenAI Vision — Tesseract 없는 환경(Render 등) 스캔 PDF OCR."""

from __future__ import annotations

import base64
import io
from typing import Any

from app.services.openai_client import get_chat_model, post_json

_VISION_OCR_PROMPT = (
    "이 문서 페이지 이미지에서 보이는 텍스트를 모두 추출하세요. "
    "한국어·영어·숫자를 원문 그대로 유지하고, 설명·주석 없이 본문 텍스트만 출력하세요. "
    "읽을 수 있는 글자가 없으면 빈 문자열만 반환하세요."
)


def ocr_image_bytes(image_bytes: bytes, *, mime_type: str = "image/png") -> str:
    encoded = base64.standard_b64encode(image_bytes).decode("ascii")
    data_url = f"data:{mime_type};base64,{encoded}"

    response = post_json(
        "/chat/completions",
        {
            "model": get_chat_model(),
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": _VISION_OCR_PROMPT},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                }
            ],
            "max_tokens": 4096,
            "temperature": 0,
        },
        timeout=180,
    )

    choices = response.get("choices") or []
    if not choices:
        return ""

    message = choices[0].get("message") or {}
    content = message.get("content", "")
    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                text = str(block.get("text", "")).strip()
                if text:
                    parts.append(text)
        return "\n".join(parts).strip()

    return ""


def ocr_pdf_page(page: Any, *, zoom: float) -> str:
    import fitz

    matrix = fitz.Matrix(zoom, zoom)
    pixmap = page.get_pixmap(matrix=matrix, alpha=False)
    png_bytes = pixmap.tobytes("png")
    return ocr_image_bytes(png_bytes)
