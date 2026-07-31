import json
import os
import re
import time
import urllib.error
import urllib.request
import uuid
from typing import Any

from dotenv import load_dotenv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env", encoding="utf-8-sig")

OPENAI_API_BASE = "https://api.openai.com/v1"
DEFAULT_CHAT_MODEL = "gpt-4o-mini"
DEFAULT_SUMMARY_MODEL = "gpt-4o"

# Rate limit(TPM/RPM) 시 재시도
_RATE_LIMIT_RETRIES = 5
_RATE_LIMIT_WAIT_RE = re.compile(
    r"try again in\s+([0-9]+(?:\.[0-9]+)?)\s*s",
    re.IGNORECASE,
)


def _sanitize_api_key(raw_key: str) -> str:
    # BOM, 따옴표, 공백, 복사 시 섞이는 보이지 않는 문자 제거
    api_key = raw_key.strip().strip('"').strip("'").lstrip("\ufeff")

    invisible_chars = {"\u200b", "\u200c", "\u200d", "\ufeff", "\u314a"}
    api_key = "".join(ch for ch in api_key if ch not in invisible_chars and not ch.isspace())

    return api_key


def get_api_key() -> str:
    # .env 수정 후에도 반영되도록 매번 다시 읽는다.
    load_dotenv(BASE_DIR / ".env", encoding="utf-8-sig", override=True)

    api_key = _sanitize_api_key(os.getenv("OPENAI_API_KEY", ""))

    if not api_key:
        raise ValueError("OPENAI_API_KEY is not configured.")

    if not api_key.isascii():
        raise ValueError(
            "OPENAI_API_KEY contains invalid characters. "
            "Copy the key again from the OpenAI dashboard."
        )

    if not api_key.startswith("sk-"):
        raise ValueError(
            "OPENAI_API_KEY format looks invalid. It should start with sk-."
        )

    return api_key


def get_chat_model() -> str:
    """일반 채팅·화자 분리·OCR 등 경량 작업용 모델."""
    load_dotenv(BASE_DIR / ".env", encoding="utf-8-sig", override=True)
    return os.getenv("OPENAI_CHAT_MODEL", DEFAULT_CHAT_MODEL).strip() or DEFAULT_CHAT_MODEL


def get_summary_model() -> str:
    """요약·법률 시나리오 전용 모델 (품질 우선).

    OPENAI_SUMMARY_MODEL이 없으면 gpt-4o를 쓴다.
    법률 파이프라인은 OPENAI_LEGAL_MODEL이 있으면 그쪽을 우선한다
    (`legal_pipeline.llm_util.get_legal_model`).
    전사·화자 분리는 get_chat_model()(기본 mini)을 유지해 비용을 나눈다.
    """
    load_dotenv(BASE_DIR / ".env", encoding="utf-8-sig", override=True)
    explicit = os.getenv("OPENAI_SUMMARY_MODEL", "").strip()
    if explicit:
        return explicit
    return DEFAULT_SUMMARY_MODEL


def _open_without_proxy(request: urllib.request.Request, timeout: int) -> urllib.request.addinfourl:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    return opener.open(request, timeout=timeout)


def _read_http_error(error: urllib.error.HTTPError) -> str:
    raw = error.read()
    try:
        payload = json.loads(raw.decode("utf-8"))
        return payload.get("error", {}).get(
            "message",
            raw.decode("utf-8", errors="replace"),
        )
    except Exception:
        return raw.decode("utf-8", errors="replace")


def _is_rate_limit_error(status: int, message: str) -> bool:
    if status == 429:
        return True
    lower = (message or "").lower()
    return "rate limit" in lower or "tokens per min" in lower or "tpm" in lower


def _rate_limit_sleep_seconds(message: str, *, attempt: int) -> float:
    """응답 메시지의 'try again in Xs'를 우선, 없으면 지수 백오프."""
    match = _RATE_LIMIT_WAIT_RE.search(message or "")
    if match:
        return min(90.0, float(match.group(1)) + 1.5)
    return min(60.0, 8.0 * (2**attempt))


def _friendly_rate_limit_error(message: str) -> str:
    return (
        "OpenAI 사용량 한도(분당 토큰)에 걸렸습니다. "
        "약 20~60초 후 다시 「변환 시작」을 눌러 주세요. "
        f"(상세: {message})"
    )


def post_json(path: str, payload: dict[str, Any], *, timeout: int = 120) -> dict[str, Any]:
    api_key = get_api_key()
    body = json.dumps(payload).encode("utf-8")
    last_message = ""

    for attempt in range(_RATE_LIMIT_RETRIES):
        request = urllib.request.Request(
            f"{OPENAI_API_BASE}{path}",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
        )
        try:
            with _open_without_proxy(request, timeout=timeout) as response:
                raw = response.read()
            return json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as error:
            last_message = _read_http_error(error)
            if (
                _is_rate_limit_error(error.code, last_message)
                and attempt + 1 < _RATE_LIMIT_RETRIES
            ):
                time.sleep(_rate_limit_sleep_seconds(last_message, attempt=attempt))
                continue
            if _is_rate_limit_error(error.code, last_message):
                raise RuntimeError(_friendly_rate_limit_error(last_message)) from error
            raise RuntimeError(last_message) from error

    raise RuntimeError(_friendly_rate_limit_error(last_message))


def _build_multipart_body(
    fields: dict[str, str],
    files: dict[str, tuple[str, bytes, str]],
) -> tuple[bytes, str]:
    boundary = f"----FormBoundary{uuid.uuid4().hex}"
    parts: list[bytes] = []

    for name, value in fields.items():
        parts.extend(
            [
                f"--{boundary}\r\n".encode("utf-8"),
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"),
                f"{value}\r\n".encode("utf-8"),
            ]
        )

    for name, (filename, content, content_type) in files.items():
        parts.extend(
            [
                f"--{boundary}\r\n".encode("utf-8"),
                (
                    f'Content-Disposition: form-data; name="{name}"; '
                    f'filename="{filename}"\r\n'
                ).encode("utf-8"),
                f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"),
                content,
                b"\r\n",
            ]
        )

    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(parts), boundary


def post_multipart(
    path: str,
    *,
    fields: dict[str, str],
    files: dict[str, tuple[str, bytes, str]],
    timeout: int = 120,
) -> dict[str, Any]:
    api_key = get_api_key()
    body, boundary = _build_multipart_body(fields, files)

    last_message = ""
    for attempt in range(_RATE_LIMIT_RETRIES):
        request = urllib.request.Request(
            f"{OPENAI_API_BASE}{path}",
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": f"multipart/form-data; boundary={boundary}",
            },
        )
        try:
            with _open_without_proxy(request, timeout=timeout) as response:
                raw = response.read()
            return json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as error:
            last_message = _read_http_error(error)
            if (
                _is_rate_limit_error(error.code, last_message)
                and attempt + 1 < _RATE_LIMIT_RETRIES
            ):
                time.sleep(_rate_limit_sleep_seconds(last_message, attempt=attempt))
                continue
            if _is_rate_limit_error(error.code, last_message):
                raise RuntimeError(_friendly_rate_limit_error(last_message)) from error
            raise RuntimeError(last_message) from error

    raise RuntimeError(_friendly_rate_limit_error(last_message))
