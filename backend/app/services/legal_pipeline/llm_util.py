"""법률 파이프라인 공통 LLM 호출."""

from __future__ import annotations

import json
import os
import re
from typing import Any

from dotenv import load_dotenv

from app.services.openai_client import BASE_DIR, get_summary_model, post_json

# 법률 JSON이 길고, gpt-5 reasoning 토큰도 이 한도에 포함된다.
DEFAULT_LEGAL_MAX_TOKENS = 24000
_ALLOWED_REASONING_EFFORT = frozenset(
    {"none", "minimal", "low", "medium", "high", "xhigh", "max"}
)


def get_legal_model() -> str:
    """법률 Stage 1·3용 모델. OPENAI_LEGAL_MODEL → OPENAI_SUMMARY_MODEL → gpt-4o.

    법률 시나리오 품질이 최우선이므로 OPENAI_LEGAL_MODEL에 gpt-5 계열을 권장한다.
    """
    load_dotenv(BASE_DIR / ".env", encoding="utf-8-sig", override=True)
    load = os.getenv("OPENAI_LEGAL_MODEL", "").strip()
    if load:
        return load
    return get_summary_model()


def _parse_reasoning_effort(raw: str) -> str | None:
    value = (raw or "").strip().lower()
    if not value or value in {"off", "default"}:
        return None
    if value not in _ALLOWED_REASONING_EFFORT:
        return None
    return value


def get_legal_reasoning_effort() -> str | None:
    """법률 호출용 기본 reasoning_effort (Stage별 인자가 없을 때).

    - 비움 / off / default → 파라미터 생략(모델 기본)
    - none|minimal|low|medium|high|xhigh|max → 그대로 전달
    """
    load_dotenv(BASE_DIR / ".env", encoding="utf-8-sig", override=True)
    return _parse_reasoning_effort(os.getenv("OPENAI_LEGAL_REASONING_EFFORT", ""))


def get_legal_content_reasoning_effort() -> str:
    """Stage3(본문)용 reasoning. 기본 high."""
    load_dotenv(BASE_DIR / ".env", encoding="utf-8-sig", override=True)
    parsed = _parse_reasoning_effort(
        os.getenv("OPENAI_LEGAL_CONTENT_REASONING_EFFORT", "high")
    )
    return parsed or "high"


def _uses_reasoning_api_params(model: str) -> bool:
    """gpt-5 / o-series: max_completion_tokens 사용, temperature 커스텀 불가."""
    name = (model or "").strip().lower()
    return bool(re.match(r"^(gpt-5|o1|o3|o4)", name))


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
    max_tokens: int = DEFAULT_LEGAL_MAX_TOKENS,
    timeout: int = 360,
    model: str | None = None,
    reasoning_effort: str | None = None,
) -> tuple[dict[str, Any], str]:
    """JSON object 응답을 파싱해 (dict, model_name)을 반환한다.

    잘림/깨짐 시 1회 재요청한다.
    gpt-5 / o-series는 max_completion_tokens·reasoning_effort를 쓰고
    temperature는 보내지 않는다(커스텀 값이면 400).

    reasoning_effort 인자가 있으면 그걸 쓰고, 없으면 OPENAI_LEGAL_REASONING_EFFORT.
    """
    used_model = model or get_legal_model()
    reasoning_model = _uses_reasoning_api_params(used_model)
    if reasoning_model:
        if reasoning_effort is not None:
            effort = _parse_reasoning_effort(reasoning_effort)
        else:
            effort = get_legal_reasoning_effort()
    else:
        effort = None
    working_messages = list(messages)
    last_raw = ""
    last_finish = ""
    token_budget = max(max_tokens, DEFAULT_LEGAL_MAX_TOKENS)

    for attempt in range(3):
        body: dict[str, Any] = {
            "model": used_model,
            "messages": working_messages,
            "response_format": {"type": "json_object"},
        }
        if reasoning_model:
            # reasoning 토큰이 같은 한도에 포함되므로 여유를 둔다
            body["max_completion_tokens"] = token_budget
            if effort:
                body["reasoning_effort"] = effort
        else:
            body["max_tokens"] = max_tokens
            body["temperature"] = (
                temperature if attempt == 0 else min(temperature, 0.1)
            )

        payload = post_json(
            "/chat/completions",
            body,
            timeout=timeout,
        )
        choices = payload.get("choices", [])
        if not choices:
            raise RuntimeError("GPT returned no choices.")

        choice = choices[0] if isinstance(choices[0], dict) else {}
        content = choice.get("message", {}).get("content", "")
        last_finish = str(choice.get("finish_reason") or "")
        if not isinstance(content, str) or not content.strip():
            # gpt-5: reasoning이 토큰을 다 쓰면 content가 비는 경우가 있다
            if attempt < 2 and reasoning_model:
                token_budget = max(token_budget * 2, 48000)
                if effort in {"high", "xhigh", "max", "medium"}:
                    effort = "low" if effort != "low" else effort
                working_messages = list(messages) + [
                    {
                        "role": "user",
                        "content": (
                            "이전 응답 content가 비었다"
                            f"(finish_reason={last_finish or 'unknown'}). "
                            "reasoning은 짧게 하고 **완전한 JSON object 하나**만 출력하라."
                        ),
                    }
                ]
                continue
            raise RuntimeError(
                "GPT returned empty content."
                + (f" (finish_reason={last_finish})" if last_finish else "")
            )

        last_raw = content
        try:
            parsed = parse_json_object(content)
            return parsed, str(payload.get("model", used_model))
        except RuntimeError:
            if attempt < 2:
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
