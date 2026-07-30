import json
from typing import Any

from app.services.openai_client import get_summary_model, post_json
from app.services.legal_scenario_service import generate_legal_scenario_summary

SummaryType = str

ALLOWED_SUMMARY_TYPES = {"basic", "meeting", "decision", "presentation", "legal_scenario"}

SUMMARY_MAX_TOKENS = 4096

# 타입별 상세 지시 — 출력 JSON 스키마는 공통(summary/decisions/tasks/assignees) 유지
SUMMARY_INSTRUCTIONS: dict[SummaryType, str] = {
    "basic": """【기본 요약】
목표: 원문의 핵심을 빠짐없이, 읽기 쉬운 한국어 문장으로 정리한다.

summary 작성 규칙:
1) 8~14문장. 단문 나열이 아니라 완결된 문장으로 쓴다.
2) 반드시 포함할 것: (a) 주제·목적 (b) 주요 사실·논의 (c) 금액·일자·당사자 등 구체 수치(있을 때만) (d) 결론·후속.
3) 원문에 없는 사실·숫자·이름을 만들지 않는다. 불확실하면 「원문에 명시되지 않음」으로 표시.
4) 문서/전사 구분 헤더(===== 문서 N/M =====, [p.N], [OCR] 등)는 요약에 그대로 쓰지 말고, 내용만 반영한다.

decisions: 원문에서 확정·합의된 사항을 문장형으로 3~8개. 없으면 [].
tasks: 해야 할 일·후속 조치를 「누가/무엇을/기한(있으면)」 형태로 3~10개. 없으면 [].
assignees: 원문에 나온 담당·당사자·이름만. 추측 금지. 없으면 [].""",
    "meeting": """【회의록 형식】
목표: 실제 회의록처럼 구조화된 서술형 요약을 만든다.

summary 작성 규칙 (아래 소제목을 반드시 포함하여 한 문자열로 작성):
1) 「회의 개요」: 일시·참석자·안건(원문에 있는 것만). 없으면 「미상」.
2) 「논의 내용」: 안건별 2~4문장. 찬반·이견이 있으면 구분.
3) 「핵심 발언」: 중요한 발언·합의 포인트를 문장으로 정리 (화자 라벨이 있으면 유지).
4) 「결론」: 회의에서 확정된 방향.
5) 총 분량은 10~20문장 수준. 키워드 나열 금지.

decisions: 회의에서 결정된 사항만. 「~하기로 하였다」 문장형. 없으면 [].
tasks: 「담당: ○○ / 내용: ○○ / 기한: ○○(또는 미정)」 형식 권장. 없으면 [].
assignees: 참석자·담당자 이름(원문 근거). 없으면 [].""",
    "decision": """【결정사항·할 일 중심】
목표: 실행 가능한 후속 조치 목록을 만든다. 배경 설명은 최소로 한다.

summary 작성 규칙:
1) 5~8문장으로 「무엇을 결정했고, 다음에 무엇을 해야 하는지」만 서술.
2) 배경 스토리·장황한 맥락은 생략. 결정·할 일과 직결된 사실만.
3) 금액·기한·조건이 있으면 반드시 포함.

decisions: 최우선 필드. 확정된 결정만 5~12개. 「~하기로 결정하였다」 문장형. 모호하면 decisions에 넣지 말고 tasks 또는 summary에 「확인 필요」로.
tasks: 실행 과제 5~15개. 「담당(있으면) · 과제 · 기한(있으면)」. 추측 담당자 금지.
assignees: 원문에 명시된 담당자만. 없으면 [].""",
    "presentation": """【발표자료 형식】
목표: 슬라이드에 바로 옮길 수 있는 개요를 만든다.

summary 작성 규칙 (아래 형식을 한 문자열로 유지):
슬라이드 1. 제목 — 한 줄 주제
슬라이드 2. 배경/목적 — bullet 3~5개 (「- 」로 시작)
슬라이드 3. 핵심 내용 — bullet 4~7개
슬라이드 4. 결정·성과 — bullet 3~5개 (없으면 「해당 없음」)
슬라이드 5. 다음 단계 — bullet 3~5개
규칙:
1) 각 bullet은 한 줄, 15~40자 권장. 완결된 구문.
2) 숫자·고유명사는 원문 그대로.
3) 슬라이드 제목은 한국어, 마케팅 문구·이모지 금지.

decisions: 발표에서 강조할 결정 포인트 3~6개.
tasks: Next Action 3~8개.
assignees: 발표·관련 담당자(원문). 없으면 [].""",
}


def _common_quality_rules(*, input_mode: str) -> str:
    source = "전사문" if input_mode == "transcript" else "추출 문서 텍스트"
    rules = f"""당신은 한국어 비즈니스·회의·문서 정리 전문가입니다.
입력은 {source}입니다. JSON만 출력하세요.

【공통 품질 규칙】
1) 원문에 없는 사실·숫자·날짜·이름·법조문·결론을 창작하지 마세요.
2) 모든 문장은 자연스러운 한국어 문어체. 텔레그램식 단답·이모지 금지.
3) decisions / tasks / assignees는 배열. 항목이 없으면 빈 배열 [].
4) tasks·decisions 항목은 키워드 한 단어가 아니라 완결된 문장(또는 「담당 · 과제 · 기한」 형식)으로 작성.
5) 입력에 ===== 문서 N/M: 파일명 =====, [p.N], [OCR], [OCR-AI] 같은 메타가 있으면 내용 파악에만 쓰고, summary에 메타 태그를 복사하지 마세요.
6) 여러 파일이면 파일 간 공통점·차이·모순을 summary에 짧게 반영하세요.
7) 출력 JSON 스키마(정확히 이 키만):
{{"summary":"string","decisions":["string"],"tasks":["string"],"assignees":["string"]}}
"""

    if input_mode == "document":
        rules += """
【문서(PDF·DOCX) 추가 규칙】
8) 계약·통지·청구·회의록 등 문서 성격을 파악해 summary 첫 문장에 반영하세요.
9) 금액·일자·당사자·조항번호가 있으면 우선 추출하세요. OCR 오류로 보이는 글자는 무리해서 확정하지 말고 「확인 필요」로 표시하세요.
10) 여러 문서가 합쳐진 경우, 핵심 문서별로 1~2문장씩 균형 있게 다루세요.
"""
    else:
        rules += """
【음성·영상 전사 추가 규칙】
8) 구어체·반복·말실수는 의미만 남기고 정리하세요. 불필요한 「음」「아」 등은 제거.
9) 화자 라벨이 있으면 회의록·결정에서 활용하세요. 없으면 역할 중심으로 서술.
10) 잘린 문장·잡음으로 불명확한 부분은 추측하지 말고 「확인 필요」로 표시하세요.
"""

    return rules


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
            "content": _common_quality_rules(input_mode=input_mode),
        },
        {
            "role": "user",
            "content": (
                f"요약 방식: {summary_type}\n\n"
                f"{instruction}\n\n"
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

    model = get_summary_model()

    payload = post_json(
        "/chat/completions",
        {
            "model": model,
            "messages": _build_messages(transcript, summary_type, input_mode=input_mode),
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
            "max_tokens": SUMMARY_MAX_TOKENS,
        },
        timeout=180,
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
    result["model"] = payload.get("model", model)

    return result
