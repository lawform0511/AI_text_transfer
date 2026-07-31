# Phase D — 검수·편집·발송 보고서

> **상태:** 구현 완료 (Phase D)  
> **선행:** [Phase C](phase-c.md) — `/admin` 관제  
> **다음:** Phase E — 인증·감사 로그·프로덕션

---

## 1. 목적

관제에서 **AI 초안을 편집·승인**한 뒤 **사용자 앱에 발송**한다.

- 발송 전: 세션 구간 Job의 요약·시나리오 **사용자에게 미노출**
- 발송 후: 검수본이 `/results` 및 Job 상세에 표시

---

## 2. 검수 워크플로

```
pending → in_review → approved → [발송] → sent
         ↑___________|          |
         (반려)                   (종료 — 수정 불가)
```

| 상태 | 의미 |
| --- | --- |
| `pending` | 검수 대기 |
| `in_review` | 검수 중 |
| `approved` | 승인 (발송 가능) |
| `sent` | 사용자 발송 완료 |

전이 규칙은 `backend/app/services/review_workflow.py`에서 강제.

---

## 3. API

### Admin

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| `GET` | `/api/admin/segments/{id}/draft` | 검수 초안 조회 |
| `PUT` | `/api/admin/segments/{id}/draft` | 요약·legal_scenario 편집 저장 |
| `PATCH` | `/api/admin/segments/{id}/review-status` | 상태 변경 (전이 검증) |
| `POST` | `/api/admin/segments/{id}/send` | 승인본 사용자 발송 |

### 사용자

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| `GET` | `/api/deliveries` | 발송된 결과 목록 |
| `GET` | `/api/deliveries/{segment_id}` | 발송 상세 (검수본 Job) |

`GET /api/jobs/{id}` — 세션 구간 Job은 `delivery_blocked` / `is_delivered` 반영.

---

## 4. 데이터

**meeting_segments** (Phase D 컬럼):

- `approved_summary_json` — 관제 편집 초안
- `review_notes` — 검수 메모
- `approved_at`, `sent_at`

**job_artifacts**:

- `approved_delivery` — 발송 시점 최종본 JSON

---

## 5. 화면

| 경로 | 역할 |
| --- | --- |
| `/admin/segments/{id}` | 편집기·워크플로·발송 |
| `/results` | 사용자 — 받은 결과 목록 |
| `/results/{segment_id}` | 발송본 상세 |
| `/jobs/{id}` | 발송 전 안내 / 발송 후 링크 |

---

## 6. 테스트

```bash
cd backend
.venv\Scripts\python scripts/test_integration.py --phase all
# 통합 테스트 (Phase B/C/D)

```powershell
cd backend
.venv\Scripts\python scripts/test_integration.py --phase bc
.venv\Scripts\python scripts/test_integration.py --phase d
.venv\Scripts\python scripts/test_integration.py --phase all
```
```

---

## 7. 관련 파일

| 영역 | 파일 |
| --- | --- |
| 보고 | `docs/reports/phase-d.md` |
| 워크플로 | `backend/app/services/review_workflow.py` |
| 발송 | `backend/app/services/delivery_service.py` |
| Job 마스킹 | `backend/app/services/job_store.py` |
| API | `backend/app/routers/admin.py`, `deliveries.py` |
| UI | `frontend/src/app/admin/segments/`, `frontend/src/app/results/` |

---

## 8. 변경 이력

| 날짜 | 내용 |
| --- | --- |
| 2026-07-07 | Phase D — 검수·편집·발송 |
