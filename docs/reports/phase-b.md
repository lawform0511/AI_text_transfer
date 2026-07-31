# Phase B — 세션·30분 구간(Segment) 보고서

> **상태:** 구현 완료 (Phase B)  
> **선행:** [Phase A](../ROADMAP_LEGAL_CONTROL.md) — 법률 시나리오(`legal_scenario`) 요약  
> **다음:** [Phase C](phase-c.md) — 관제 대시보드

---

## 1. 목적

장시간 **회의·법률 상담 녹음**을 **30분 단위 구간(Segment)** 으로 나누어 저장하고,  
각 구간마다 **별도 Job(변환 작업)** 을 생성한다.

- Phase C(관제)에서 **구간별 검수·요약·발송**의 기반이 된다.
- Phase A(법률 시나리오)는 **각 Job에 대해 요약 타입 선택** 시 적용한다.

---

## 2. 확정 사항 (이번 Phase)

| 항목 | 결정 |
| --- | --- |
| **구간 길이** | **30분(1800초)** 슬라이스 |
| **녹음 전송** | **구간 종료 시 업로드** (1구간 = 1파일 = 1 Job) |
| **주기적 청크 업로드** | **미구현** — 추후 업데이트 예정 (본 문서·코드에 경로만 예약) |
| **자동 분할** | 30분 도달 시 **자동 구간 종료·업로드** 후 **다음 구간 녹음 계속** |
| **수동 분할** | 「구간 종료 및 업로드」버튼 |

---

## 3. 데이터 모델

```
meeting_sessions (세션 1건 = 녹음 회의·상담 1번)
  id, title, session_type, status(recording|completed)
  segment_slice_minutes (=30), created_at, updated_at, completed_at

meeting_segments (30분 구간 1개)
  id, session_id, seq(1,2,3…), slice_index, job_id → jobs
  recording_duration_sec, end_reason(manual|auto_30min|session_end)
  review_status(pending) — Phase C용
  started_at, ended_at
```

- **Job** 기존 테이블 재사용 — 구간 업로드마다 `browser_record` Job 1개 생성
- 파일 저장: `backend/storage/uploads/` (기존과 동일)

---

## 4. API

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| `POST` | `/api/sessions` | 세션 시작 |
| `GET` | `/api/sessions` | 세션 목록 |
| `GET` | `/api/sessions/{id}` | 세션 + 구간 목록 |
| `POST` | `/api/sessions/{id}/segments` | **구간 종료 + 파일 업로드** → Job·Segment 생성 |
| `POST` | `/api/sessions/{id}/complete` | 세션 종료 (status=completed) |

### 구간 업로드 (`POST .../segments`)

- `multipart/form-data`: `file`, `recording_duration_sec`, `end_reason`
- `end_reason`: `manual` | `auto_30min` | `session_end`
- 응답: `{ segment, job }` — 이후 `/jobs/{job_id}` 또는 메인에서 **변환 시작** 가능

---

## 5. 사용자 흐름

```
1. 네비 「세션 녹음」→ /sessions/record
2. 세션 제목 입력 → 「세션 시작」
3. ● 녹음 시작
4. 30분 경과 → 자동 구간 업로드 + 다음 구간 녹음
   또는 「구간 종료 및 업로드」수동
5. 「세션 종료」→ 마지막 구간 업로드 + 세션 complete
6. /sessions 또는 구간 목록 → Job 링크 → 변환·법률 시나리오 요약(Phase A)
```

---

## 6. 추후 예정 (이번 Phase 미포함)

| 기능 | 설명 |
| --- | --- |
| **주기적 청크 업로드** | 5~10분마다 partial upload → 서버 merge (관제 실시간 확인용) |
| **관제 대시보드** | Phase C — 구간별 재생·검수 |
| **검수·발송** | Phase D |

> 청크 방식은 API·UI 설계만 [ROADMAP](../ROADMAP_LEGAL_CONTROL.md)에 남기고, **코드에는 구현하지 않음**.

---

## 7. 화면

| 경로 | 역할 |
| --- | --- |
| `/sessions` | 세션 목록 |
| `/sessions/record` | 30분 구간 녹음·업로드 |
| `/jobs`, `/jobs/[id]` | 구간 Job 변환·결과 (기존) |

---

## 8. 제한·주의

- Render Free: 구간·Job 많을수록 **디스크·슬립** 이슈 (기존과 동일)
- 구간 업로드만 하고 **변환은 자동 실행하지 않음** — 사용자가 Job에서 진행
- 30분 자동 분할은 **프론트 타이머** 기준 (브라우저 탭 백그라운드 시 타이머 지연 가능)

---

## 9. 관련 파일

| 영역 | 파일 |
| --- | --- |
| 보고 | `docs/reports/phase-b.md` (이 문서) |
| 로드맵 | `docs/ROADMAP_LEGAL_CONTROL.md` |
| DB | `backend/app/db/models.py` |
| API | `backend/app/routers/sessions.py` |
| 서비스 | `backend/app/services/session_service.py` |
| UI | `frontend/src/app/sessions/`, `frontend/src/lib/session-api.ts` |

---

## 10. 변경 이력

| 날짜 | 내용 |
| --- | --- |
| 2026-07-07 | Phase B 구현 — 30분 구간·구간 종료 업로드 |
