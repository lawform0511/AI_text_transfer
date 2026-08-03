"""Stage 3 — ledger + law만으로 고밀도 case_report 작성 (서술 밀도, 라벨 금지)."""

from __future__ import annotations

import json
from typing import Any

from app.services.legal_pipeline.llm_util import (
    chat_json,
    get_legal_content_reasoning_effort,
)


CASE_REPORT_SCHEMA = """{
  "dispute_intake": { "...": "기존과 동일" },
  "executive_summary": "string",
  "legal_issues": ["string"],
  "follow_up_tasks": ["string"],
  "risks_and_cautions": ["string"],
  "case_report": {
    "title": "string",
    "subtitle": "string",
    "site_line": "string",
    "sources_line": "string",
    "part1": {
      "case_name": "string",
      "client_rows": [{"label":"string","value":"string"}],
      "opponent_intro": "string",
      "opponents": [{"role":"string","rows":[{"label":"string","value":"string"}]}],
      "related_site": [{"label":"string","value":"string"}],
      "dispute_start": "string",
      "dispute_causes": [
        "【표제】...\\n행위 주체·시기·매체·고지 내용·동기·수법이 자연스러운 문장으로 드러나는 단락. 원문 인용·증거 ID·법적 의미 포함. '누가:'/'무엇을:' 라벨 금지."
      ],
      "litigation_status": [{"label":"string","value":"string"}]
    },
    "part2": {
      "fact_summary": "string",
      "issues": [{
        "title": "쟁점 N. 질문형",
        "body": "쟁점 제기 사유를 5문장 이상. 주체·시기·고지내용·왜 쟁점인지·입증방법이 문장 안에 드러날 것(라벨 나열 금지)",
        "citation_title": "법령·판례 표제",
        "citation": "법문/판시 요지 전문 (짧게 자르지 말 것)",
        "application": "본건 적용·시사점·회피전략을 5문장 이상. 증거 ID·조문·판례를 교차 인용"
      }],
      "remedy_table": [{"path":"string","content":"string","effectiveness":"string"}],
      "strategy_bullets": [
        "N순위 — 표제\\n(문장1)...\\n(문장2)...\\n(문장3)...\\n(문장4)...\\n(문장5)... 각 순위 본문 5문장 이상"
      ]
    },
    "part3": {
      "title": "string",
      "intro": "string",
      "steps": [{
        "title": "Step N. ...",
        "bullets": ["조치·경로·목적을 일반 문장으로 구체화 (라벨 금지)"],
        "grid_headers": ["자료","취득 경로","확인 목적"],
        "grid_rows": [["string","string","string"]],
        "comment": "실무 코멘트: 결론 1문장 + 이유 + 원인 + 근거(조문·증거·실무위험) 포함 4문장 이상"
      }],
      "choice_table": [{"option":"string","pros":"string","cons":"string"}]
    },
    "part4": {
      "steps_table": [{"step":"1","action":"string","legal_basis":"string","purpose":"string"}],
      "limitations": ["string"],
      "disclaimer_note": "string"
    }
  }
}"""


SIX_W_RULES = """
【서술 밀도 — 육하원칙은 '내용'이지 '라벨'이 아니다】
문서에 "누가:", "언제:", "어디서:", "무엇을:", "왜:", "어떻게:" 같은
표제 나열을 쓰지 말 것. 그 정보가 일반 문장 안에 자연스럽게 드러나면 된다.
한 문장으로 끝내는 항목은 전부 실패다.

1) part1.dispute_causes (각 항목 250자 이상, 최소 7개)
형식:
【표제】짧은 라벨
이어서 단락: 행위 주체·상대, 시기(없으면 공란 이유), 매체·장소,
구체적 고지 내용(원문 인용 필수), 의사결정에 미친 영향, 고지 수법·반복·증거 ID.
마지막에 원문·증거 / 법적 의미(현재사실 단정 vs 미래예측) 1~2문장.

2) part2.issues (최소 7개)
- body: 5문장 이상. 사실 → 법리상 질문 → 입증 포인트 (라벨 없이)
- citation: 조문/판례 요지를 충분히 (한 줄 요약 금지)
- application: 5문장 이상. 본건 연결, 유리/불리, 청구 배치, 필요 증거, 상대 반박 예상

3) part2.strategy_bullets (1~5순위, 각 항목 5문장 이상·400자 이상)
형식: "N순위 — 표제" 다음 줄부터 본문.
조치 내용, 수행 주체·경로, 이 순위인 이유, 근거 증거·조문, 미이행 위험이
문장으로 포함될 것 (라벨 금지).

4) part3.steps[].comment (실무 코멘트)
비우지 말 것. 최소 4문장·220자.
구성: (결론) → (이유) → (원인·배경) → (근거: 조문·증거·실무관행) → (실무상 주의)

5) part3.steps[].bullets 도 조치·경로·목적·서류를 일반 문장으로 쓸 것.
"""


DENSITY_RULES = """
분량·밀도:
- case_report 전체 14000자 이상
- dispute_causes 각 항목 250자+, 7개+
- issues 각 body 180자+, application 180자+, 7개+
- strategy_bullets 각 400자+·문장 5개+, 5개 순위
- steps comment 각 220자+ (비어 있으면 실패)
- 원문 인용 부호 16회 이상
- 불리 선례 별도 쟁점 필수
"""


def _system_prompt() -> str:
    return f"""당신은 한국 부동산·상가 분양 허위고지 사건의 「변호사 검토용 시나리오 보고서」 초안 작성기다.
ledger.json과 law.json만 근거로 쓴다. 없는 사실은 "(공란 — 이유)"로만 둔다.

절대 금지: 가능할 수 있다 / 여부 검토 필요 / 법적 자문 요청 / 전문가 상담 / 미상 / 관련자
시공사 브랜드를 주된 피고로 쓰지 말 것. 동어반복 금지. JSON만 출력.

{SIX_W_RULES}

{DENSITY_RULES}

제1부 case_name은 청구권원+목적 한 문장(80자+).
제3부 title은 사건 특화. Step 2에는 서류 수집 grid.

Schema 요지:
{CASE_REPORT_SCHEMA}
"""


def build_content(
    ledger: dict[str, Any],
    law: dict[str, Any],
    *,
    validation_feedback: str | None = None,
) -> dict[str, Any]:
    ledger_payload = {k: v for k, v in ledger.items() if not k.startswith("_")}
    quote_bank = [
        {
            "id": q.get("id"),
            "화자": q.get("화자"),
            "성질": q.get("성질"),
            "원문": q.get("원문"),
            "출처": q.get("출처"),
            "쟁점태그": q.get("쟁점태그"),
        }
        for q in (ledger_payload.get("quotes") or [])[:40]
    ]
    user = (
        "【작성 지시】핵심원인·쟁점·권고전략·실무코멘트를 길게 써라. "
        "주체·시기·매체·행위·동기·수법이 문장 안에 드러나게 하되 "
        "'누가:'/'무엇을:' 같은 라벨은 쓰지 마라. 한 문장으로 끝내지 마라.\n\n"
        "【인용 은행】\n"
        f"{json.dumps(quote_bank, ensure_ascii=False)}\n\n"
        "【모순·패턴】\n"
        f"{json.dumps({'contradictions': ledger_payload.get('contradictions'), 'patterns': ledger_payload.get('patterns')}, ensure_ascii=False)}\n\n"
        "【당사자·숫자·서류·타임라인】\n"
        f"{json.dumps({'parties': ledger_payload.get('parties'), 'numbers': ledger_payload.get('numbers'), 'documents': ledger_payload.get('documents'), 'timeline': ledger_payload.get('timeline')}, ensure_ascii=False)}\n\n"
        "【law.json】\n"
        f"{json.dumps(law, ensure_ascii=False)}\n\n"
        "고밀도 content JSON을 작성하라."
    )
    if validation_feedback:
        user += (
            "\n\n이전 초안 검증 실패. 짧은 문장은 서술 밀도를 높여 다시 작성하라 "
            "(라벨 나열 금지, 내용만 풍부하게):\n"
            f"{validation_feedback}"
        )

    parsed, model = chat_json(
        [
            {"role": "system", "content": _system_prompt()},
            {"role": "user", "content": user},
        ],
        temperature=0.2,
        max_tokens=12288,
        reasoning_effort=get_legal_content_reasoning_effort(),
    )
    parsed["_model"] = model
    return parsed
