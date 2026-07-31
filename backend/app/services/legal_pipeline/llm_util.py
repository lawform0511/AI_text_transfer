"""법률 파이프라인 공통 LLM 호출."""

from __future__ import annotations

import json
import os
import re
from typing import Any

from app.services.openai_client import get_summary_model, post_json


def get_legal_model() -> str:
    """법률 Stage 1·3용 모델. OPENAI_LEGAL_MODEL → OPENAI_SUMMARY_MODEL → gpt-4o."""
    load = os.getenv("OPENAI_LEGAL_MODEL", "").strip()
    if load:
        return load
    return get_summary_model()


def chat_json(
    messages: list[dict[str, str]],
    *,
    temperature: float,
    # TPM 한도(예: 30k)에서 한 요청이 너무 크게 잡히지 않도록 기본값 하향
    max_tokens: int = 8192,
    timeout: int = 360,
    model: str | None = None,
) -> tuple[dict[str, Any], str]:
    """JSON object 응답을 파싱해 (dict, model_name)을 반환한다."""
    used_model = model or get_legal_model()
    payload = post_json(
        "/chat/completions",
        {
            "model": used_model,
            "messages": messages,
            "response_format": {"type": "json_object"},
            "temperature": temperature,
            "max_tokens": max_tokens,
        },
        timeout=timeout,
    )
    choices = payload.get("choices", [])
    if not choices:
        raise RuntimeError("GPT returned no choices.")

    content = choices[0].get("message", {}).get("content", "")
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("GPT returned empty content.")

    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as error:
        raise RuntimeError("GPT response is not valid JSON.") from error

    if not isinstance(parsed, dict):
        raise RuntimeError("GPT response must be a JSON object.")

    return parsed, str(payload.get("model", used_model))


def split_source_chunks(text: str, *, max_chars: int = 48000) -> list[str]:
    """긴 자료를 문서 구분·길이 기준으로 나눈다."""
    text = text.strip()
    if len(text) <= max_chars:
        return [text]

    parts = re.split(r"(?====== 문서 \d+/\d+:)", text)
    parts = [p.strip() for p in parts if p.strip()]
    if len(parts) <= 1:
        # 문서 구분자가 없으면 단순 슬라이스
        return [text[i : i + max_chars] for i in range(0, len(text), max_chars)]

    chunks: list[str] = []
    buf = ""
    for part in parts:
        if buf and len(buf) + len(part) + 2 > max_chars:
            chunks.append(buf)
            buf = part
        else:
            buf = f"{buf}\n\n{part}".strip() if buf else part
    if buf:
        chunks.append(buf)
    return chunks or [text]
