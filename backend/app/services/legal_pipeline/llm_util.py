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


def _strip_code_fence(text: str) -> str:
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _balance_json(fragment: str) -> str:
    """잘린 JSON에 닫는 괄호를 붙여 복구를 시도한다."""
    in_string = False
    escape = False
    stack: list[str] = []
    for ch in fragment:
        if escape:
            escape = False
            continue
        if ch == "\\":
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch in "{[":
            stack.append("}" if ch == "{" else "]")
        elif ch in "}]" and stack and stack[-1] == ch:
            stack.pop()

    out = fragment.rstrip()
    # 문자열 중간에서 잘린 경우 따옴표 닫기
    if in_string:
        out += '"'
    # trailing comma 제거
    out = re.sub(r",\s*$", "", out)
    while stack:
        out += stack.pop()
    return out


def parse_json_object(text: str) -> dict[str, Any]:
    """모델 응답에서 JSON object를 최대한 복구해 파싱한다."""
    cleaned = _strip_code_fence(text)
    candidates = [cleaned]

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start >= 0:
        if end > start:
            candidates.append(cleaned[start : end + 1])
        candidates.append(_balance_json(cleaned[start:]))

    last_error: Exception | None = None
    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError as error:
            last_error = error
            continue
        if isinstance(parsed, dict):
            return parsed
        last_error = RuntimeError("GPT response must be a JSON object.")

    raise RuntimeError("GPT response is not valid JSON.") from last_error


def chat_json(
    messages: list[dict[str, str]],
    *,
    temperature: float,
    # 너무 낮으면 긴 법률 JSON이 잘려 invalid JSON이 된다
    max_tokens: int = 12288,
    timeout: int = 360,
    model: str | None = None,
) -> tuple[dict[str, Any], str]:
    """JSON object 응답을 파싱해 (dict, model_name)을 반환한다.

    잘림/깨짐 시 1회 재요청한다.
    """
    used_model = model or get_legal_model()
    working_messages = list(messages)
    last_raw = ""
    last_finish = ""

    for attempt in range(2):
        payload = post_json(
            "/chat/completions",
            {
                "model": used_model,
                "messages": working_messages,
                "response_format": {"type": "json_object"},
                "temperature": temperature if attempt == 0 else min(temperature, 0.1),
                "max_tokens": max_tokens,
            },
            timeout=timeout,
        )
        choices = payload.get("choices", [])
        if not choices:
            raise RuntimeError("GPT returned no choices.")

        choice = choices[0] if isinstance(choices[0], dict) else {}
        content = choice.get("message", {}).get("content", "")
        last_finish = str(choice.get("finish_reason") or "")
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("GPT returned empty content.")

        last_raw = content
        try:
            parsed = parse_json_object(content)
            return parsed, str(payload.get("model", used_model))
        except RuntimeError:
            if attempt == 0:
                working_messages = list(messages) + [
                    {
                        "role": "user",
                        "content": (
                            "이전 응답이 유효한 JSON이 아니거나 중간에 잘렸다"
                            f"(finish_reason={last_finish or 'unknown'}). "
                            "이번에는 더 짧게라도 **완전한 JSON object 하나**만 출력하라. "
                            "설명·마크다운·코드펜스 금지."
                        ),
                    }
                ]
                continue
            raise RuntimeError(
                "GPT response is not valid JSON."
                + (f" (finish_reason={last_finish})" if last_finish else "")
            )

    raise RuntimeError(
        "GPT response is not valid JSON."
        + (f" preview={last_raw[:120]!r}" if last_raw else "")
    )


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
