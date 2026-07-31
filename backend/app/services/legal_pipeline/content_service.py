"""Stage 3 — ledger + law만으로 고밀도 case_report 작성 (육하원칙)."""

from __future__ import annotations

import json
from typing import Any

from app.services.legal_pipeline.llm_util import chat_json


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
        "【표제】...\\n누가: ...\\n언제: ...\\n어디서: ...\\n무엇을: ...\\n왜: ...\\n어떻게: ...\\n원문·증거: 「...」[E-n]\\n법적 의미: ..."
      ],
      "litigation_status": [{"label":"string","value":"string"}]
    },
    "part2": {
      "fact_summary": "string",
      "issues": [{
        "title": "쟁점 N. 질문형",
        "body": "쟁점 제기 사유를 육하원칙으로 5문장 이상 (누가·언제·무엇을·왜 쟁점인지·어떻게 입증할지)",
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
        "bullets": ["육하원칙으로 구체화"],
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
【육하원칙(누가·언제·어디서·무엇을·왜·어떻게) — 전 본문 강제】
한 문장으로 끝내는 항목은 전부 실패다. 각 항목은 아래 형식을 지킨다.

1) part1.dispute_causes (각 항목 250자 이상, 최소 7개)
형식(줄바꿈 유지):
【표제】짧은 라벨
누가: 행위자(직원명·역할 가능하면) / 상대(의뢰인·수분양자)
언제: 일시·시기(자료에 없으면 공란 이유)
어디서: 홍보관·문자·카톡 등 매체·장소
무엇을: 구체적 고지·행위 내용 (원문 인용 필수)
왜: 의사결정·계약 체결에 미친 영향 / 분쟁으로 이어진 이유
어떻게: 고지 방법·반복·서면화 회피·차단 등 수법 + 증거 ID
원문·증거: 「…」[E-n] (출처)
법적 의미: 현재사실 단정 vs 미래예측 구분, 청구 구성상 위치 1~2문장

2) part2.issues (최소 7개)
- body: 5문장 이상. 쟁점이 되는 사실(육하) → 법리상 질문 → 입증 포인트
- citation: 조문/판례 요지를 충분히 (한 줄 요약 금지)
- application: 5문장 이상. 본건 사실과의 연결, 유리/불리, 청구 배치, 필요 증거, 상대방 반박 예상

3) part2.strategy_bullets (1~5순위, 각 항목 5문장 이상·400자 이상)
형식: "N순위 — 표제" 다음 줄부터 본문.
각 순위에 반드시 포함: 무엇을 하는지 / 누가·어디서 하는지 / 왜 이 순위인지 /
어떤 증거·조문에 기대는지 / 안 하면 어떤 위험이 있는지

4) part3.steps[].comment (실무 코멘트)
비우지 말 것. 최소 4문장·220자.
구성: (결론) → (이유) → (원인·배경) → (근거: 조문·증거·실무관행) → (실무상 주의)
한 줄 격언("중요하다")만 쓰면 실패.

5) part3.steps[].bullets 도 가능하면 육하(무엇을·어디서·무슨서류·왜)를 문장으로 쓸 것.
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
        "【작성 지시】육하원칙으로 길게 써라. 핵심원인·쟁점·권고전략·실무코멘트를 "
        "한 문장으로 끝내지 마라.\n\n"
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
            "\n\n이전 초안 검증 실패. 특히 짧은 문장을 육하원칙으로 늘려 다시 작성하라:\n"
            f"{validation_feedback}"
        )

    parsed, model = chat_json(
        [
            {"role": "system", "content": _system_prompt()},
            {"role": "user", "content": user},
        ],
        temperature=0.2,
        max_tokens=16000,
    )
    parsed["_model"] = model
    return parsed
