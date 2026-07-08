# Phase C — 관제 대시보드 보고서

> **상태:** 구현 완료 (Phase C)  
> **선행:** [Phase B](phase-b.md) — 세션·30분 구간  
> **다음:** [Phase D](phase-d.md) — 검수·발송 워크플로

---

## 1. 목적

운영자(관제)가 **세션·구간(Segment)** 을 시간순으로 확인하고,  
**오디오·전사·법률 시나리오 초안**을 검토한 뒤 **검수 상태**를 변경할 수 있는 최소 관제 화면.

- 사용자 앱(`/`, `/sessions`)과 분리 — **`/admin`**
- UI는 기능 확인 수준 (미관·친화성 최소)
- 인증 없음 — **Phase E**에서 보호 예정

---

## 2. 구현 범위

| 항목 | 내용 |
| --- | --- |
| **경로** | `/admin`, `/admin/sessions/{id}`, `/admin/segments/{id}` |
| **세션 목록** | 상태·검수 필터, 구간·검수 집계 |
| **타임라인** | 세션 내 구간 seq 순 표시 |
| **구간 상세** | 오디오 재생, 전사, legal_scenario JSON, 검수 상태 변경 |
| **API** | `/api/admin/*` |

### Phase C 미포함 (Phase D)

- 요약·시나리오 **편집기**
- 승인 → 사용자 앱 **발송** 연동
- 관제 **로그인**

---

## 3. API

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| `GET` | `/api/admin/overview` | 세션·구간·검수 집계 |
| `GET` | `/api/admin/sessions` | 세션 목록 (status, session_type, review_status 필터) |
| `GET` | `/api/admin/sessions/{id}` | 세션 + 구간 + Job 요약 |
| `GET` | `/api/admin/segments/{id}` | 구간 상세 |
| `PATCH` | `/api/admin/segments/{id}/review-status` | pending / in_review / approved / sent |
| `GET` | `/api/admin/jobs/{job_id}/audio` | 구간 오디오 스트리밍 |

---

## 4. 검수 상태 (`review_status`)

| 값 | 의미 |
| --- | --- |
| `pending` | 검수 대기 (기본) |
| `in_review` | 검수 중 |
| `approved` | 승인 (Phase D 발송 전) |
| `sent` | 사용자 발송 완료 (Phase D) |

---

## 5. 법률 시나리오 규칙 강화 (Phase C 동반)

`legal_scenario_service.py` 프롬프트·스키마를 **상담기록/사건정리 초안** 수준으로 구체화:

- `document_header` — 사건명, 상담 유형, 기록 일시 힌트
- `factual_timeline` — confirmed / alleged / inferred 구분
- `claims_and_positions` — 당사자 주장·입장 + 전사 인용
- `disputed_or_unverified` — 미확인·분쟁
- `scenarios.legal_considerations`, `procedural_next_steps`
- `required_documents`
- 문어체·3인칭, 승소/패소 단정 금지, 조문·판례 창작 금지
- 인용 대조(공백 정규화) 및 짧은 인용 경고

---

## 6. 관련 파일

| 영역 | 파일 |
| --- | --- |
| 보고 | `docs/reports/phase-c.md` (이 문서) |
| API | `backend/app/routers/admin.py` |
| 서비스 | `backend/app/services/admin_service.py` |
| 법률 | `backend/app/services/legal_scenario_service.py` |
| UI | `frontend/src/app/admin/` |
| 클라이언트 | `frontend/src/lib/admin-api.ts` |

---

## 7. 변경 이력

| 날짜 | 내용 |
| --- | --- |
| 2026-07-07 | Phase C — `/admin` 관제 + legal_scenario 규칙 구체화 |
