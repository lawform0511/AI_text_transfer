"""육하원칙 서술 보강.

라벨(누가:/무엇을: …)을 문서에 붙이는 것이 목적이 아니다.
주체·시기·매체·행위·동기·수법이 일반 문장 안에서 드러나도록 분량·밀도를 맞춘다.
"""

from __future__ import annotations

import re
from typing import Any

_LABEL_LINE = re.compile(
    r"^(?:누가|언제|어디서|무엇을|왜|어떻게|누가·어디서|무엇을 다툴지|"
    r"왜 이 쟁점이 승패를 가르는지|어떻게 입증할지)\s*[:：]\s*",
    re.MULTILINE,
)
_INLINE_LABEL = re.compile(
    r"(?:누가|언제|어디서|무엇을|왜|어떻게|누가·어디서)\s*[:：]\s*"
)


def sentence_count(text: str) -> int:
    parts = [p.strip() for p in re.split(r"(?<=[.。!?？\n])\s*", text or "") if p.strip()]
    if not parts and (text or "").strip():
        return 1
    return max(len(parts), 1 if (text or "").strip() else 0)


def strip_six_w_labels(text: str) -> str:
    """문서에 남은 육하 라벨 접두어만 제거한다. 내용은 유지."""
    t = text or ""
    t = _LABEL_LINE.sub("", t)
    t = _INLINE_LABEL.sub("", t)
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def has_narrative_density(
    text: str,
    *,
    min_len: int = 200,
    min_sentences: int = 4,
) -> bool:
    """육하 '라벨' 여부가 아니라 서술 밀도만 본다."""
    t = strip_six_w_labels(text or "")
    return len(t) >= min_len and sentence_count(t) >= min_sentences


# 하위 호환: 예전 이름 (라벨 필수 아님)
def looks_like_six_w(text: str) -> bool:
    return has_narrative_density(text)


def expand_cause_from_quote(quote: dict[str, Any], *, index: int = 1) -> str:
    tags = "·".join(quote.get("쟁점태그") or []) or "허위·과장 고지"
    speaker = quote.get("화자") or "(공란 — 화자 특정 자료 부족)"
    source = quote.get("출처") or "(공란 — 출처 파일명 미기재)"
    nature = quote.get("성질") or "의견"
    qid = quote.get("id") or f"E-{index}"
    raw = quote.get("원문") or ""
    return (
        f"【표제】{tags}\n"
        f"{speaker}는 {source} 매체를 통해 수분양자(의뢰인 측)에게 "
        f"「{raw}」라는 취지로 대출·임대·전매·임차 등 거래 조건을 고지하였다. "
        f"정확한 발언 일시는 원본 대화·녹취 타임스탬프로 확정할 필요가 있으며, "
        f"자료상으로는 홍보관 상담 또는 문자·카카오톡 과정에서 확인된다. "
        f"이 고지는 의뢰인의 분양 의사결정과 계약 체결에 직접 영향을 주는 핵심 조건으로 "
        f"제시되어, 사후 사실이 다르면 기망·표시광고 위법의 중심 사실이 된다. "
        f"표현의 성질은 '{nature}'로 정리되므로, 확정적·단정적 현재사실인지 여부를 "
        f"중심으로 청구를 구성하고 동일 취지의 정형 문자·반복 상담과 교차 확인한다.\n"
        f"원문·증거: 「{raw}」[{qid}] ({source})\n"
        f"법적 의미: '{nature}'인 경우 미래예측과 현재사실 단정을 구별한다. "
        f"현재사실·검증가능 고지는 민법 제110조·표시광고법 제3조·제10조 주장의 축으로, "
        f"순수 수익 예측은 불리 선례(과장·광고) 회피를 위해 비중을 낮춘다."
    )


def expand_cause_from_text(text: str, *, ledger: dict[str, Any]) -> str:
    cleaned = strip_six_w_labels(text)
    if has_narrative_density(cleaned, min_len=250, min_sentences=5):
        return cleaned
    title = cleaned.split("—")[0].strip() if "—" in cleaned else cleaned[:40]
    quote = None
    for q in ledger.get("quotes") or []:
        raw = str(q.get("원문") or "")
        if raw and raw[:20] in cleaned:
            quote = q
            break
    if quote:
        return expand_cause_from_quote(quote)
    sample = next(iter(ledger.get("quotes") or []), {})
    return (
        f"【표제】{title or '분쟁의 핵심원인'}\n"
        f"제출 자료상 행위자 성명은 녹취·문자 화자 표기로 재확인할 필요가 있고, "
        f"상대는 수분양자(의뢰인 측)이다. "
        f"구체 일시는 원본으로 확정하되, 홍보관 상담·문자·카카오톡 등 제출 매체에서 "
        f"확인된 고지·판촉이 문제된다. "
        f"핵심 내용은 다음과 같다. {cleaned} "
        f"위 내용은 계약 체결의 중요 동기로 작용한 것으로 정리되며, "
        f"사후 불일치 시 기망·표시광고 쟁점의 출발점이 된다. "
        f"원문 인용·모순·패턴(ledger)과 대조하여 단정/예측을 구분하고 입증 계획을 짠다.\n"
        f"원문·증거: 「{sample.get('원문') or '(공란 — 대응 인용 추가 필요)'}」"
        f"[{sample.get('id') or 'E-?'}]\n"
        f"법적 의미: 청구원인 구성 시 검증 가능한 현재사실을 전면에, "
        f"수익·시세 장담은 보조 사실로 배치한다."
    )


def expand_strategy_item(text: str, *, rank: int) -> str:
    cleaned = strip_six_w_labels(text)
    if sentence_count(cleaned) >= 5 and len(cleaned) >= 400:
        return cleaned
    head = cleaned.strip()
    if "순위" in head[:12]:
        title_line = head.split("\n", 1)[0]
    else:
        title_line = f"{rank}순위 — {head[:80]}"

    templates = {
        1: (
            f"{title_line}\n"
            "확보된 문자·녹취 인용을 「수익 보장 발언」이 아니라 "
            "「검증 가능한 현재 사실의 허위 고지」로 재분류한 증거 표(일시·화자·원문·성질)를 만든다. "
            "의뢰인 측이 원본 대화·녹취 타임라인을 정리하고, 소송팀이 각 발언에 "
            "성질(현재사실 단정/미래예측/권유) 태그를 붙인다. "
            "불리 선례는 추상적 수익·대출 '가능' 설명을 기망으로 보기 어렵다고 하므로, "
            "청구의 중심축을 바꾸지 않으면 기각 위험이 크다. "
            "근거는 ledger 인용 성질·보증금 비율 모순·표시광고법 제3조 광고 해당성·민법 제110조이다. "
            "이 작업을 생략하면 진술 대 진술로 전락하고 사실조회 질문도 흐려지며, "
            "상대방의 '과장·청약의 유인' 항변에 그대로 노출된다."
        ),
        2: (
            f"{title_line}\n"
            "금융기관·임차 관련 법인·관할 구청에 사실조회·정보공개청구를 신청하여 "
            "대출 한도 보장 약정 존부, 임차 확정 여부, 신고 광고안과 실제 문자의 차이를 확인한다. "
            "소송 계속 중 법원 사실조회(민사소송법 제294조)와 구청 정보공개 창구를 활용한다. "
            "허위성을 객관 문서로 고정하지 못하면 현재사실 단정 주장도 예측으로 평가된다. "
            "대출 80%·임차 확정·분양광고안 불일치 등 ledger 핵심 태그와 건축물분양법 제6조가 근거다. "
            "조회 없이 소만 제기하면 입증 부담이 전부 원고에게 남고, "
            "변론에서 추상적 설명으로 축소되기 쉽다."
        ),
        3: (
            f"{title_line}\n"
            "주위적으로 민법 제110조 사기취소·제741조 반환을 구하고, "
            "예비적으로 표시광고법 제10조 및 민법 제750조·제756조 손해배상을 병합한다. "
            "시행사·분양대행 법인·기망 직원을 공동피고로 검토하고, "
            "계약서상 분양자가 신탁사이면 신탁사를 추가한다. "
            "취소가 배척되어도 표시광고·불법행위로 회수 경로를 남기기 위함이다. "
            "표시광고법 제10조 무과실·제11조 손해액 인정, 사용자책임 제756조, 공동불법행위가 근거다. "
            "단일 청구만 두면 불리 선례에 막혔을 때 구제수단이 없고, "
            "피고 특정 오류 시 원상회복 집행이 공전한다."
        ),
        4: (
            f"{title_line}\n"
            "동일 시리얼·동일 문구를 받은 수분양자를 규합해 공동소송·집단 대응을 검토한다. "
            "의뢰인 네트워크·비상대책위 등 기존 연락망을 활용하되 개인정보는 마스킹한다. "
            "조직적 판촉 정황은 개인 일탈 항변을 약화시키고 협상력·입증력을 동시에 높인다. "
            "ledger patterns(시리얼 중복·정형 문구)와 민사소송법 제65조 공동소송이 근거다. "
            "규합 없이 단독으로 가면 상대방은 '과장 상담'으로 축소 주장하기 쉽고, "
            "비용·증거 수집 부담이 한쪽에 집중된다."
        ),
        5: (
            f"{title_line}\n"
            "중도금·잔금 납부 시 이의 유보 또는 공탁을 검토하고, "
            "취소 의사표시 내용증명을 납부·전매에 앞서 발송한다. "
            "내용증명은 시행사·신탁사 등 계약상 상대방의 등기·계약상 주소로 보낸다. "
            "납입 중단은 위약금 몰취, 이의 없는 이행은 법정추인(민법 제145조) 위험이 있다. "
            "민법 제146조 행사기간, 제145조 추인, 계약서 위약 조항, 내용증명의 도달 증명이 근거다. "
            "전매를 먼저 진행하면 추인으로 평가되어 취소 주장이 봉쇄될 수 있고, "
            "위약 상태에 빠지면 협상 레버리지가 급격히 떨어진다."
        ),
    }
    return templates.get(rank, templates[1])


def expand_issue_fields(issue: dict[str, Any], *, law_item: dict[str, Any] | None = None) -> dict[str, Any]:
    out = dict(issue)
    body = strip_six_w_labels(str(out.get("body") or ""))
    application = strip_six_w_labels(str(out.get("application") or ""))
    title = str(out.get("title") or "쟁점")

    if len(body) < 180 or sentence_count(body) < 5:
        cite = str(out.get("citation") or (law_item or {}).get("요지") or (law_item or {}).get("법문") or "")
        out["body"] = (
            f"{title}에 관한 쟁점은 제출 자료상 특정 고지·광고가 계약·불법행위·표시광고 책임의 "
            f"구성요건을 충족하는지에 있다. "
            f"어떤 주체가 언제·어떤 매체로 어떤 설명을 했는지는 ledger 인용으로 특정한다. "
            f"다툴 핵심은 해당 설명이 구체적 거래조건·현재사실인지, 추상적 수익 예측인지의 구별이다. "
            f"불리 선례는 후자를 기망으로 보기 어렵다고 하므로 전자로 재구성하지 못하면 청구가 약해진다. "
            f"원문 인용, 사실조회, 광고안 대조, 모순·패턴 증거를 결합해 입증한다. "
            f"관련 법리 요지: {cite[:220]}"
        )
    else:
        out["body"] = body

    if len(application) < 180 or sentence_count(application) < 5:
        out["application"] = (
            f"본건에서는 위 법리·조문을 대출한도·임차 확정·전매 확약·문자 정형 광고에 대응시킨다. "
            f"유리한 지점은 검증 가능 현재사실 고지와 표시광고법 무과실 구조이다. "
            f"불리한 지점은 수익·시세·'대출 가능'류 표현이 과장·광고로 평가될 위험이다. "
            f"따라서 주위적 청구는 현재사실 허위에, 예비적 청구는 표시광고·사용자책임에 배치한다. "
            f"필요 증거는 원본 대화·녹취, 금융기관·임차 법인 사실조회, 구청 분양광고안이다. "
            f"상대방은 청약의 유인·일반적 예상이라 반박할 것이므로, 사전 재구성이 필수다. "
            f"{application}".strip()
        )
    else:
        out["application"] = application
    return out


def expand_comment(comment: str, *, step_title: str) -> str:
    cleaned = strip_six_w_labels(comment)
    if sentence_count(cleaned) >= 4 and len(cleaned) >= 220:
        return cleaned
    base = cleaned.strip() or f"{step_title} 단계의 실무상 핵심이다."
    return (
        f"{base} "
        f"이 단계에서 증거의 형태·도달·청구 구성을 고정하지 못하면 "
        f"이후 소송에서 조작·추인·위약 다툼에 노출된다. "
        f"상가 분양 허위고지 사건은 구두·문자 증거가 중심이고, "
        f"상대방은 과장·개인 일탈로 축소하려는 유인이 크다. "
        f"민법 제110조·제145조·제146조, 표시광고법 제3조·제5조·제10조, "
        f"사실조회(민소법 제294조) 및 원본 보전 필요성이 근거다. "
        f"전매·이의 없는 납부·조기 형사고소는 각각 추인·위약·불송치의 부작용이 있으므로 "
        f"순서를 지키며 문서로 남겨야 한다."
    )
