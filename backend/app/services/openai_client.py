import json
import os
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


def post_json(path: str, payload: dict[str, Any], *, timeout: int = 120) -> dict[str, Any]:
    api_key = get_api_key()
    body = json.dumps(payload).encode("utf-8")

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
    except urllib.error.HTTPError as error:
        raise RuntimeError(_read_http_error(error)) from error

    return json.loads(raw.decode("utf-8"))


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
    except urllib.error.HTTPError as error:
        raise RuntimeError(_read_http_error(error)) from error

    return json.loads(raw.decode("utf-8"))
