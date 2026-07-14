import json
from typing import Any

from app.services.openai_client import get_chat_model, post_json

from app.services.legal_scenario_service import generate_legal_scenario_summary

SummaryType = str

ALLOWED_SUMMARY_TYPES = {"basic", "meeting", "decision", "presentation", "legal_scenario"}

SUMMARY_INSTRUCTIONS: dict[SummaryType, str] = {
    "basic": (
        "전체 내용을 5~8문장으로 간결하게 요약하세요. "
        "핵심 주제와 결론을 중심으로 정리하세요."
    ),
    "meeting": (
        "회의록 형식으로 정리하세요. "
        "회의 주제, 논의 흐름, 핵심 발언, 결론 순으로 작성하세요."
    ),
    "decision": (
        "결정사항과 후속 할 일을 중심으로 정리하세요. "
        "모호한 내용은 추측하지 말고 텍스트에 근거해서 작성하세요."
    ),
    "presentation": (
        "발표자료용 개요를 작성하세요. "
        "슬라이드 제목과 bullet 형태로 읽기 쉽게 정리하세요."
    ),
}


def _build_messages(
    transcript: str,
    summary_type: SummaryType,
    *,
    input_mode: str = "transcript",
) -> list[dict[str, str]]:
    instruction = SUMMARY_INSTRUCTIONS[summary_type]
    source_label = "전사 텍스트" if input_mode == "transcript" else "추출된 문서 텍스트"

    return [
        {
            "role": "system",
            "content": (
                "You are a Korean meeting assistant. "
                "Analyze the transcript and return JSON only. "
                "Use this schema exactly:\n"
                "{"
                '"summary": "string", '
                '"decisions": ["string"], '
                '"tasks": ["string"], '
                '"assignees": ["string"]'
                "}"
            ),
        },
        {
            "role": "user",
            "content": (
                f"요약 방식: {summary_type}\n"
                f"지시사항: {instruction}\n\n"
                f"{source_label}:\n{transcript}"
            ),
        },
    ]


def _parse_summary_content(content: str) -> dict[str, Any]:
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError as error:
        raise RuntimeError("GPT summary response is not valid JSON.") from error

    summary = parsed.get("summary", "")
    decisions = parsed.get("decisions", [])
    tasks = parsed.get("tasks", [])
    assignees = parsed.get("assignees", [])

    if not isinstance(summary, str):
        summary = str(summary)
    if not isinstance(decisions, list):
        decisions = []
    if not isinstance(tasks, list):
        tasks = []
    if not isinstance(assignees, list):
        assignees = []

    return {
        "summary": summary.strip(),
        "decisions": [str(item).strip() for item in decisions if str(item).strip()],
        "tasks": [str(item).strip() for item in tasks if str(item).strip()],
        "assignees": [str(item).strip() for item in assignees if str(item).strip()],
    }


def generate_summary(
    transcript: str,
    summary_type: SummaryType,
    *,
    input_mode: str = "transcript",
) -> dict[str, Any]:
    if summary_type not in ALLOWED_SUMMARY_TYPES:
        raise ValueError(f"Unsupported summary type: {summary_type}")

    if summary_type == "legal_scenario":
        return generate_legal_scenario_summary(transcript, input_mode=input_mode)

    if not transcript.strip():
        raise ValueError("Transcript is empty.")

    payload = post_json(
        "/chat/completions",
        {
            "model": get_chat_model(),
            "messages": _build_messages(transcript, summary_type, input_mode=input_mode),
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
        },
    )

    choices = payload.get("choices", [])
    if not choices:
        raise RuntimeError("GPT returned no summary result.")

    message = choices[0].get("message", {})
    content = message.get("content", "")

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("GPT summary content is empty.")

    result = _parse_summary_content(content)
    result["summary_type"] = summary_type
    result["model"] = payload.get("model", get_chat_model())

    return result
