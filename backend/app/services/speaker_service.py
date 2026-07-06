import json
from typing import Any

from app.services.openai_client import get_chat_model, post_json


def _build_messages(transcript: str) -> list[dict[str, str]]:
    return [
        {
            "role": "system",
            "content": (
                "You are a Korean transcript formatter. "
                "The transcript has no speaker labels. "
                "Split it into turns by speaker using conversational context "
                "(question/answer flow, tone changes, greetings). "
                "Label speakers as '화자 1', '화자 2', ... consistently. "
                "IMPORTANT: Do not add, remove, translate, or invent any content. "
                "Only segment the existing text and assign speaker labels. "
                "If you truly cannot tell speakers apart, put everything under '화자 1'. "
                "Return JSON only with this schema:\n"
                '{"segments": [{"speaker": "화자 1", "text": "string"}]}'
            ),
        },
        {
            "role": "user",
            "content": f"전사 텍스트:\n{transcript}",
        },
    ]


def _format_dialogue(segments: list[dict[str, Any]]) -> str:
    lines: list[str] = []

    for segment in segments:
        speaker = str(segment.get("speaker", "화자")).strip() or "화자"
        text = str(segment.get("text", "")).strip()

        if not text:
            continue

        lines.append(f"{speaker}: {text}")

    return "\n\n".join(lines)


def separate_speakers(transcript: str) -> str:
    """전사 텍스트를 화자별 대화 형태로 나눈다.

    Whisper는 화자 정보를 주지 않으므로, GPT가 문맥으로 화자를 추정해
    '화자 1 / 화자 2' 형태로 라벨링한다. (음성 분석이 아닌 추정이므로 참고용)
    """
    if not transcript.strip():
        raise ValueError("Transcript is empty.")

    payload = post_json(
        "/chat/completions",
        {
            "model": get_chat_model(),
            "messages": _build_messages(transcript),
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
        },
    )

    choices = payload.get("choices", [])
    if not choices:
        raise RuntimeError("GPT returned no speaker result.")

    content = choices[0].get("message", {}).get("content", "")

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("GPT speaker content is empty.")

    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as error:
        raise RuntimeError("GPT speaker response is not valid JSON.") from error

    segments = parsed.get("segments", [])

    if not isinstance(segments, list) or not segments:
        raise RuntimeError("GPT speaker response has no segments.")

    dialogue = _format_dialogue(segments)

    if not dialogue.strip():
        raise RuntimeError("Formatted dialogue is empty.")

    return dialogue
