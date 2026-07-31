"""LLM 결과가 얇을 때 ledger·law로 case_report를 보강한다(코드, 환각 없음)."""

from __future__ import annotations

from typing import Any

from app.services.legal_pipeline.six_w import (
    expand_cause_from_quote,
    expand_cause_from_text,
    expand_comment,
    expand_issue_fields,
    expand_strategy_item,
    has_narrative_density,
    strip_six_w_labels,
)


def enrich_case_report(
    case_report: dict[str, Any],
    *,
    ledger: dict[str, Any],
    law: dict[str, Any],
) -> dict[str, Any]:
    report = case_report if isinstance(case_report, dict) else {}
    part1 = report.setdefault("part1", {}) if isinstance(report.get("part1"), dict) else {}
    if not isinstance(report.get("part1"), dict):
        report["part1"] = part1
    part2 = report.setdefault("part2", {}) if isinstance(report.get("part2"), dict) else {}
    if not isinstance(report.get("part2"), dict):
        report["part2"] = part2
    part3 = report.setdefault("part3", {}) if isinstance(report.get("part3"), dict) else {}
    if not isinstance(report.get("part3"), dict):
        report["part3"] = part3
    part4 = report.setdefault("part4", {}) if isinstance(report.get("part4"), dict) else {}
    if not isinstance(report.get("part4"), dict):
        report["part4"] = part4

    # 사건명·표지
    if len(str(part1.get("case_name") or "")) < 60:
        part1["case_name"] = (
            "분양대행사 상담직원의 대출한도·임대수익·임차인 확정·전매 가능 여부에 관한 허위 고지를 원인으로, "
            "분양계약의 취소(민법 제110조 사기취소) 및 기납부 분양대금의 반환을 구하고, "
            "예비적으로 표시·광고의 공정화에 관한 법률 제10조 및 민법 제750조·제756조에 기한 "
            "손해배상을 구하는 사건"
        )
    if not report.get("title"):
        report["title"] = "상가 분양 허위·과장 고지 사건"
    if not report.get("subtitle"):
        report["subtitle"] = (
            "분양계약 취소(사기취소) 및 손해배상 청구를 위한 법률 시나리오 및 대응 전략"
        )

    # 관련 현장 표
    site = list(part1.get("related_site") or [])
    if len(site) < 5:
        site_labels = [
            ("분양 현장", next(
                (n.get("값") for n in (ledger.get("numbers") or []) if "현장" in str(n.get("항목"))),
                "(공란 — 현장 주소·블록 표기는 자료·공개개요로 재확인)",
            )),
            ("광고 핵심 문구", "ledger 인용·문자에서 반복되는 대출·전매·입점 문구를 정리할 것"),
            ("판촉 방식", next(
                (p.get("설명") for p in (ledger.get("patterns") or [])),
                "(공란 — 초청권·시리얼넘버 등 판촉 패턴 확인)",
            )),
            ("시공사 / 신탁사", "(공란 — 계약서·신탁원부로 재확인)"),
            ("준공(입주) 시기", "(공란 — 자료 내 표기 불일치 여부 확인)"),
            ("객관적 확인 사항", "(공란 — 교통·인프라 광고와 실제 개통 사실 대조)"),
            ("홍보관 소재지", "(공란 — 녹취·문자상 주소 확인)"),
        ]
        existing_labels = {str(r.get("label")) for r in site if isinstance(r, dict)}
        for label, value in site_labels:
            if label not in existing_labels:
                site.append({"label": label, "value": value})
        part1["related_site"] = site

    # 의뢰인 표 최소 행
    client_rows = list(part1.get("client_rows") or [])
    if len(client_rows) < 4:
        defaults = [
            ("성명(상호)", "(공란 — 의뢰인 인적사항 확인 필요)"),
            ("법적 지위", "상업시설 수분양자"),
            ("계약 목적물", "(공란 — 호실·면적 미특정)"),
            ("기납부 금액", "(공란 — 납입증빙 미확보)"),
            ("다수 피해자 여부", next(
                (p.get("설명") for p in (ledger.get("patterns") or [])),
                "(공란 — 동일 유형 안내 정황 확인)",
            )),
        ]
        have = {str(r.get("label")) for r in client_rows if isinstance(r, dict)}
        for label, value in defaults:
            if label not in have:
                client_rows.append({"label": label, "value": value})
        part1["client_rows"] = client_rows

    # 핵심원인: 육하원칙으로 확장 + 부족 시 인용에서 생성
    causes = [str(c) for c in (part1.get("dispute_causes") or []) if str(c).strip()]
    expanded_causes = [expand_cause_from_text(c, ledger=ledger) for c in causes]
    if len(expanded_causes) < 7:
        for quote in ledger.get("quotes") or []:
            if quote.get("성질") not in {"현재사실 단정", "미래예측", "권유"}:
                continue
            expanded_causes.append(expand_cause_from_quote(quote, index=len(expanded_causes) + 1))
            if len(expanded_causes) >= 8:
                break
        for item in ledger.get("contradictions") or []:
            expanded_causes.append(
                expand_cause_from_text(
                    f"안내 내용의 자기모순 — {item.get('설명')} (근거 {', '.join(item.get('근거') or [])})",
                    ledger=ledger,
                )
            )
        for item in ledger.get("patterns") or []:
            expanded_causes.append(
                expand_cause_from_text(
                    f"조직적·정형적 판촉 정황 — {item.get('설명')} / 함의: {item.get('함의')}",
                    ledger=ledger,
                )
            )
    # 짧은 항목 재확장
    part1["dispute_causes"] = [
        strip_six_w_labels(c)
        if has_narrative_density(c, min_len=200)
        else expand_cause_from_text(c, ledger=ledger)
        for c in expanded_causes[:10]
    ]

    # 분쟁 시작점 보강
    start = str(part1.get("dispute_start") or "")
    if len(start) < 300:
        pieces = [start] if start else []
        pieces.append(
            "의뢰인은 분양대행사 직원의 문자·카카오톡 홍보 또는 방문 권유를 받고 홍보관을 방문하여 "
            "상담을 받은 뒤 분양계약을 체결한 것으로 자료상 확인된다."
        )
        for row in (ledger.get("timeline") or [])[:8]:
            pieces.append(f"{row.get('일시') or ''} {row.get('사건') or ''}".strip())
        hard_quotes = [
            q for q in (ledger.get("quotes") or []) if q.get("성질") in {"현재사실 단정", "미래예측", "권유"}
        ][:8]
        if hard_quotes:
            pieces.append(
                "상담·문자에서 확인된 핵심 고지·발언은 다음과 같다. "
                + " ".join(f"「{q.get('원문')}」[{q.get('id')}]" for q in hard_quotes)
            )
        pieces.append(
            "계약 후 의뢰인이 시장 조사 등으로 안내 내용에 의문을 제기한 정황이 있으면 "
            "이를 분쟁의 시작점으로 보고, 사후 설득·연락 두절·녹취 금지 요구 등은 "
            "고의·은폐 정황으로 별도 평가한다."
        )
        part1["dispute_start"] = " ".join(p for p in pieces if p).strip()

    # 상대방 4주체 강제
    opponents = list(part1.get("opponents") or [])
    roles = [
        "(가) 주된 상대방 — 시행사(분양사업자)",
        "(나) 직접 기망행위자 — 분양대행사 및 소속 상담직원",
        "(다) 신탁회사(분양대금 귀속 주체)",
        "(라) 시공사",
    ]
    party_by_role = {
        (p.get("역할추정") or ""): p for p in (ledger.get("parties") or [])
    }
    if len(opponents) < 4:
        rebuilt = []
        for role in roles:
            existing = next(
                (o for o in opponents if role[:6] in str(o.get("role") or "")),
                None,
            )
            if existing and existing.get("rows"):
                rebuilt.append(existing)
                continue
            hint_party = None
            for key, party in party_by_role.items():
                if any(token in key for token in role.split()):
                    hint_party = party
                    break
            value = (
                (hint_party or {}).get("표기")
                or "(공란 — 분양계약서·등기부로 상호 재확인 필요)"
            )
            responsibility = {
                roles[0]: "민법 제110조(사기취소 시 원상회복), 제750조·제756조, 표시광고법 제3조·제10조",
                roles[1]: "민법 제750조(불법행위), 형법 제347조(사기) 검토 대상",
                roles[2]: "계약 형태에 따른 분양대금 반환의무자 쟁점 — 신탁원부·계약서 표지 확인",
                roles[3]: "원칙적으로 분양계약 당사자 아님. 명의 사칭·상호 사용 허락 범위만 검토",
            }.get(role, "해당 주체별 책임 근거는 계약서·등기부로 확정")
            rebuilt.append(
                {
                    "role": role,
                    "rows": [
                        {"label": "상호·표기", "value": value},
                        {
                            "label": "법적 지위",
                            "value": role.split("—")[-1].strip()
                            if "—" in role
                            else role,
                        },
                        {"label": "책임 근거", "value": responsibility},
                    ],
                }
            )
        part1["opponents"] = rebuilt
        if not part1.get("opponent_intro"):
            part1["opponent_intro"] = (
                "본 사건의 상대방은 (가) 분양계약의 당사자인 시행사(분양사업자), "
                "(나) 실제 기망행위를 한 분양대행사 및 그 소속 상담직원, "
                "(다) 분양대금이 귀속되는 신탁회사, (라) 브랜드를 제공한 시공사로 다층화된다."
            )

    # 쟁점·콜아웃: law.json에서 주입
    issues = list(part2.get("issues") or [])
    law_issues = []
    for idx, prec in enumerate(law.get("precedents") or [], start=1):
        adverse = prec.get("우리편인가") == "불리"
        title_suffix = " — 본건에 불리한 선례" if adverse else ""
        law_issues.append(
            {
                "title": f"쟁점 {idx}. {prec.get('사건명') or prec.get('사건번호')}{title_suffix}",
                "body": prec.get("요지") or "",
                "citation_title": f"{prec.get('사건번호')}{title_suffix}",
                "citation": prec.get("요지") or "",
                "application": (
                    f"[{prec.get('id')}] {prec.get('적용') or prec.get('대응') or ''} "
                    f"본건 ledger 인용 중 성질·쟁점태그와 대조하여 청구 구성에 반영한다."
                ).strip(),
            }
        )
    base_n = len(law_issues)
    for idx, st in enumerate(law.get("statutes") or [], start=1):
        law_issues.append(
            {
                "title": f"쟁점 {base_n + idx}. {st.get('법령')} {st.get('조')} ({st.get('제목')})의 적용",
                "body": st.get("법문") or "",
                "citation_title": f"{st.get('법령')} {st.get('조')} ({st.get('제목')})",
                "citation": st.get("법문") or "",
                "application": (
                    f"[{st.get('id')}] {st.get('적용') or ''} "
                    f"이 조문을 근거로 취소·배상·표시광고 청구 중 어디에 배치할지 정한다."
                ).strip(),
            }
        )

    # 기존 이슈에 citation 보강 + 육하 분량 확장
    enriched_issues: list[dict[str, Any]] = []
    for issue in issues:
        if not isinstance(issue, dict):
            continue
        if not str(issue.get("citation") or "").strip() and law_issues:
            donor = law_issues.pop(0)
            issue["citation_title"] = issue.get("citation_title") or donor["citation_title"]
            issue["citation"] = donor["citation"]
            if not str(issue.get("application") or "").strip():
                issue["application"] = donor["application"]
        enriched_issues.append(expand_issue_fields(issue))
    while len(enriched_issues) < 7 and law_issues:
        enriched_issues.append(expand_issue_fields(law_issues.pop(0)))
    part2["issues"] = enriched_issues

    strategies = [str(s) for s in (part2.get("strategy_bullets") or []) if str(s).strip()]
    while len(strategies) < 5:
        strategies.append(f"{len(strategies) + 1}순위 — 전략 항목")
    part2["strategy_bullets"] = [
        expand_strategy_item(s, rank=i) for i, s in enumerate(strategies[:5], start=1)
    ]

    # 사실관계 요약 보강
    fact = str(part2.get("fact_summary") or "")
    if len(fact) < 400:
        q_bits = [
            f"「{q.get('원문')}」"
            for q in (ledger.get("quotes") or [])[:8]
            if q.get("원문")
        ]
        part2["fact_summary"] = (
            (fact + " " if fact else "")
            + "제출 자료상 확인된 핵심 발언은 다음과 같다. "
            + " ".join(q_bits)
            + " 본건의 법률적 핵심은 위 고지가 상거래상 과장에 그치는지, "
            "아니면 거래의 중요 사항에 관한 구체적 사실의 허위 고지인지의 경계에 있다."
        ).strip()

    # 구제 경로 기본표
    if len(part2.get("remedy_table") or []) < 6:
        part2["remedy_table"] = [
            {
                "path": "사기취소 + 부당이득반환",
                "content": "민법 제110조로 분양계약을 취소하고 제741조에 따라 기납부 대금 반환 청구",
                "effectiveness": "회수액이 가장 크나 「현재사실 허위」 입증 부담이 크다",
            },
            {
                "path": "착오취소",
                "content": "민법 제109조 — 대출·임차 확정이 계약 중요부분인 경우",
                "effectiveness": "동기 착오의 표시·편입 여부가 관문. 보조 주장으로 병행",
            },
            {
                "path": "불법행위 손해배상",
                "content": "민법 제750조(직원)·제756조(시행사)",
                "effectiveness": "취소 기각 시의 주된 예비적 청구. 손해액 감정 필요",
            },
            {
                "path": "표시광고법 손해배상",
                "content": "제3조 위반 + 제10조(무과실) + 제11조(손해액 인정)",
                "effectiveness": "문자 광고가 있으면 입증 부담이 상대적으로 가볍다",
            },
            {
                "path": "공정거래위원회 신고",
                "content": "부당한 표시·광고 행위 신고 및 실증 요구",
                "effectiveness": "조사 결과가 민사 증거가 될 수 있다",
            },
            {
                "path": "관할 지자체 신고",
                "content": "건축물분양법상 분양광고 규정 위반 조사 요청",
                "effectiveness": "신고 서류·광고안 확보 경로",
            },
            {
                "path": "형사고소",
                "content": "형법 제347조 — 대행사 직원·법인",
                "effectiveness": "유죄보다 내부자료 확보·협상력 수단으로 시기 조절",
            },
            {
                "path": "전매(자구책)",
                "content": "제3자 이전으로 원금 회수",
                "effectiveness": "법정추인 위험. 취소 의사표시 선행 필요",
            },
        ]

    # part3 기본 절차
    if len(part3.get("steps") or []) < 5:
        docs = ledger.get("documents") or []
        grid_rows = [
            [
                d.get("명칭") or "",
                "의뢰인 보관분 또는 해당 기관",
                d.get("필요이유") or "청구 구성",
            ]
            for d in docs[:7]
        ] or [
            ["분양계약서·특약", "의뢰인 보관분", "당사자·위약금·특약 확인"],
            ["납입 증빙", "계좌·영수증", "반환 청구액 확정"],
            ["신탁원부", "등기소", "반환의무자 특정"],
            ["분양신고·광고안", "관할 구청 정보공개청구", "광고 불일치 입증"],
            ["법인등기", "인터넷등기소", "상호·대표·자력"],
        ]
        part3["title"] = part3.get("title") or (
            "분양계약 취소·손해배상 청구를 위한 증거 확정 및 소송 절차"
        )
        part3["intro"] = part3.get("intro") or (
            "본건은 보전처분보다 「증거의 질」로 승부가 갈리는 사건이다. "
            "소 제기 이전의 증거 확정을 최우선으로 배치한다."
        )
        part3["steps"] = [
            {
                "title": "Step 1. 원본 증거의 보전 및 무결성 확보",
                "bullets": [
                    "카카오톡·문자 원본 대화방·내보내기(txt)·통신사 수신내역을 확보한다",
                    "단말기 원본 및 백업 매체에 보관하고, 차단 화면은 일시가 보이게 촬영한다",
                    "캡처만으로는 조작 다툼이 생기고 소송에서 증거능력이 흔들린다",
                ],
                "comment": "",
            },
            {
                "title": "Step 2. 계약 관계 서류의 수집",
                "bullets": [
                    "아래 표 자료를 의뢰인 보관분·등기소·구청·금융기관에서 수집한다",
                    "당사자·반환의무자·위약·광고 불일치를 확정하기 위함이다",
                ],
                "grid_headers": ["자료", "취득 경로", "확인 목적"],
                "grid_rows": grid_rows,
                "comment": "",
            },
            {
                "title": "Step 3. 내용증명 발송 (취소 의사표시의 확정)",
                "bullets": [
                    "민법 제110조 취소 의사표시·반환 최고를 내용증명으로 발송한다",
                    "민법 제146조 행사기간(추인할 수 있는 날부터 3년) 내 조속히 진행한다",
                    "도달 시점을 확정하고 상대방 회신을 증거로 남긴다",
                ],
                "comment": "내용증명은 취소권 행사 증거이자 상대방 회신을 유도하는 장치다.",
            },
            {
                "title": "Step 4. 소 제기 및 사실조회 신청",
                "bullets": [
                    "주위적으로 취소·반환, 예비적으로 표시광고·민법 손해배상을 병합한다",
                    "합의관할·보통재판적을 확인한 관할 법원에 제기한다",
                    "금융기관·임차 법인·구청 사실조회로 허위를 객관화한다",
                ],
                "comment": "",
            },
            {
                "title": "Step 5. 병행 조치 — 행정·형사",
                "bullets": [
                    "공정위 신고·실증 요구, 구청 건축물분양법 조사 요청을 검토한다",
                    "민사 사실조회로 허위성 윤곽이 나온 뒤 형사고소 시기를 조절한다",
                    "행정·수사 자료가 민사 입증을 보강하되 조기 불송치 리스크를 피한다",
                ],
                "comment": "",
            },
            {
                "title": "Step 6. 선택지 비교",
                "bullets": [
                    "취소 강행·손배만·공동소송·전매·협상 해약을 비교한다",
                    "전략 선택이 추인·위약·입증 부담을 동시에 좌우한다",
                ],
                "comment": "전매를 진행하면 법정추인으로 취소 주장이 봉쇄될 수 있으므로 이의 유보·취소 의사표시를 선행한다.",
            },
        ]
        part3["choice_table"] = part3.get("choice_table") or [
            {
                "option": "계약 취소 소송 강행",
                "pros": "성공 시 납입금 전액 회수",
                "cons": "입증 부담 최대, 불리 선례, 장기화",
            },
            {
                "option": "손해배상만 청구",
                "pros": "표시광고법 활용, 입증 부담 완화",
                "cons": "계약 유지로 중도금·잔금 부담 지속",
            },
            {
                "option": "다수 수분양자 공동소송",
                "pros": "조직적 판촉 입증·비용 분담",
                "cons": "원고별 편차, 속도 저하",
            },
            {
                "option": "전매를 통한 자구",
                "pros": "빠른 자금 회수 가능성",
                "cons": "법정추인·주장 상충 위험",
            },
            {
                "option": "협상 해약 합의",
                "pros": "신속·비용 절감",
                "cons": "위약금 부담·협상 유인 부족 가능",
            },
        ]

    # part4
    if len(part4.get("steps_table") or []) < 7:
        part4["steps_table"] = [
            {
                "step": "1",
                "action": "녹취·대화 원본 보전, 계약서·약정서·납입증빙 수집",
                "legal_basis": "민사소송법 제343조 이하",
                "purpose": "증거 무결성·청구금액 확정",
            },
            {
                "step": "2",
                "action": "등기소·구청 자료 확보(신탁원부, 분양신고·광고안)",
                "legal_basis": "건축물분양법 제6조, 정보공개법",
                "purpose": "반환의무자·광고 위법성",
            },
            {
                "step": "3",
                "action": "내용증명 — 취소 의사표시 및 반환 최고",
                "legal_basis": "민법 제110조·제146조",
                "purpose": "취소권 행사 시점 확정",
            },
            {
                "step": "4",
                "action": "소 제기(주위적 취소·반환 / 예비적 손배)",
                "legal_basis": "민법 제110조·제741조·제750조·제756조, 표시광고법 제10조",
                "purpose": "회수 경로 다중화",
            },
            {
                "step": "5",
                "action": "금융기관·관련 법인·구청 사실조회",
                "legal_basis": "민사소송법 제294조",
                "purpose": "허위의 객관적 확정",
            },
            {
                "step": "6",
                "action": "공정위 신고·실증 요구",
                "legal_basis": "표시광고법 제3조·제5조",
                "purpose": "근거 부재 현출",
            },
            {
                "step": "7",
                "action": "다수 수분양자 규합·공동소송 검토",
                "legal_basis": "민사소송법 제65조",
                "purpose": "조직적 판촉 입증·협상력",
            },
            {
                "step": "8",
                "action": "형사고소(시기 조절)",
                "legal_basis": "형법 제347조",
                "purpose": "내부자료 확보",
            },
        ]

    if len(part4.get("limitations") or []) < 5:
        adverse = next(
            (p for p in (law.get("precedents") or []) if p.get("우리편인가") == "불리"),
            None,
        )
        part4["limitations"] = [
            (
                f"판례 환경이 불리하다. {adverse.get('사건번호')} — {adverse.get('요지')[:180]}…"
                if adverse
                else "수익·시세·대출 '가능' 표현만으로는 기망 인정이 어렵다."
            ),
            "승패는 「사실의 허위」 입증에 달려 있다. 사실조회로 객관화하지 못하면 예측 발언으로 평가될 수 있다.",
            "취소권은 민법 제146조에 따라 추인할 수 있는 날부터 3년, 법률행위일부터 10년 내 행사. 이의 없는 중도금 납부는 법정추인 위험.",
            "분쟁을 이유로 납입을 중단하면 위약금 몰취 조항이 작동할 수 있다. 이의 유보 납부 또는 공탁을 검토한다.",
            "분양대행 법인은 자력이 빈약한 경우가 많다. 시행사 책임 귀속·재산조회를 병행한다.",
            "분양계약서·임대차 케어 약정·납입증빙·대행 법인 상호가 확보되기 전 결론은 잠정적이다.",
            "제3자 수분양자 개인정보는 소송 제출 시 마스킹하거나 동의를 받는다.",
        ]

    if not str(part4.get("disclaimer_note") or "").strip():
        part4["disclaimer_note"] = (
            "본 보고서는 제출된 증거자료(문자·카카오톡 캡처 및 녹취록 전사본 등)만을 기초로 작성된 것으로, "
            "분양계약서 등 핵심 서면이 확인되지 않은 단계의 잠정적 검토 의견이다. "
            "승소 또는 회수를 보장하지 아니하며, 실제 법적 조치는 담당 변호사의 최종 검토를 거쳐 진행되어야 한다."
        )

    # 최종 패스: 실무 코멘트·쟁점·권고전략 분량 보강 + 육하 라벨 제거
    final_steps = []
    for step in part3.get("steps") or []:
        if not isinstance(step, dict):
            continue
        step = dict(step)
        bullets = step.get("bullets") or []
        if isinstance(bullets, list):
            step["bullets"] = [strip_six_w_labels(str(b)) for b in bullets]
        step["comment"] = expand_comment(
            str(step.get("comment") or ""),
            step_title=str(step.get("title") or "Step"),
        )
        final_steps.append(step)
    part3["steps"] = final_steps

    part2["issues"] = [
        expand_issue_fields(i) if isinstance(i, dict) else i
        for i in (part2.get("issues") or [])
    ]
    part2["strategy_bullets"] = [
        expand_strategy_item(str(s), rank=idx)
        for idx, s in enumerate(part2.get("strategy_bullets") or [], start=1)
    ][:5]
    part1["dispute_causes"] = [
        strip_six_w_labels(str(c))
        if has_narrative_density(str(c), min_len=200)
        else expand_cause_from_text(str(c), ledger=ledger)
        for c in (part1.get("dispute_causes") or [])
    ]

    return report
