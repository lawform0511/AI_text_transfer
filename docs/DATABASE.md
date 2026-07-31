# SQLite 데이터베이스 설계

> **상태:** 구현 완료 (SQLAlchemy + `backend/storage/jobs.db`)  
> **DB 제품:** SQLite 3  
> **파일 위치:** `backend/storage/jobs.db`

---

## 1. 설계 원칙

### 1-1. 왜 SQLite인가

| 조건 | SQLite |
| --- | --- |
| 프로젝트 컨셉 | FastAPI 단일 서버 MVP, job·변환 이력 영구 저장 |
| 비용 | 무료, 별도 DB 서버 불필요 |
| 관리 | 파일 하나(`jobs.db`), 백업 = 파일 복사 |

트래픽·다중 서버가 필요해지면 PostgreSQL로 마이그레이션 가능 (SQLAlchemy 모델 재사용).

### 1-2. DB에 넣을 것 / 넣지 않을 것

| 구분 | DB | storage/ 디스크 |
| --- | --- | --- |
| Job 메타·상태 | ✅ | — |
| 입력 구분 (첨부 vs 앱 녹음) | ✅ `source_type` | — |
| 원본 녹음 (m4a, webm …) | ✅ 경로·메타만 | ✅ 바이너리 |
| transcript, dialogue | ✅ 텍스트 + 경로 | ✅ .txt (백업·호환) |
| summary (JSON) | ✅ JSON + 경로 | ✅ .json |
| **다운로드 클릭** | ❌ **저장하지 않음** | — |
| 생성 문서 (docx/hwp …) | ⚠️ 선택: job당 형식별 **최대 1행** (캐시) | ⚠️ 덮어쓰기 캐시 |

**다운로드 버튼:** 서버가 파일을 만들어 응답 → 브라우저 Blob → **사용자 PC에 저장**.  
클릭할 때마다 DB/서버에 복사본을 쌓지 **않는다**.

### 1-3. 입력 구분 (`source_type`)

| 값 | 사용자 행동 | 파일 예시 |
| --- | --- | --- |
| `file_upload` | PC/폰에서 파일 선택 | `메트라이프.m4a` |
| `video_upload` | 영상 파일 첨부 (mp4, mov, mkv 등) | `meeting.mp4` |
| `browser_record` | 화면 ● 녹음 시작/정지 | `recording_1712345678.webm` |
| `document_upload` | PDF·DOCX 문서 1~10개 첨부 | `계약서.pdf 외 2건` |

같은 파이프라인(업로드 → 전사/추출 → 요약 → 다운로드)을 타지만, **목록·필터에서 출처를 구분**한다.

---

## 2. ER 개요

```
jobs (작업 1건 = 변환 1번)
  │
  ├── job_artifacts (변환 단계별 산출물, 종류당 최대 1행)
  │     original_audio | transcript | dialogue | summary
  │     document_docx | document_pptx | document_hwp | document_hwpx  (선택 캐시)
  │
  └── (파일 바이너리는 storage/, DB에는 경로·텍스트·메타)
```

---

## 3. 테이블 정의

### 3-1. `jobs` — 변환 작업

| 컬럼 | 타입 | 설명 |
| --- | --- | --- |
| `id` | TEXT PK | UUID hex (`job_id`) |
| `source_type` | TEXT NOT NULL | `file_upload` \| `browser_record` |
| `status` | TEXT NOT NULL | `uploaded`, `transcribing`, `transcribed`, `summarizing`, `completed`, `failed` |
| `original_filename` | TEXT NOT NULL | 사용자에게 보이는 파일명 |
| `summary_type` | TEXT | `basic`, `meeting`, `decision`, `presentation` |
| `summary_model` | TEXT | 예: `gpt-4o-mini-2024-07-18` |
| `recording_duration_sec` | INTEGER | 앱 녹음 시 길이(초). 첨부 파일은 NULL |
| `error_message` | TEXT | 실패 시 메시지 |
| `created_at` | TEXT NOT NULL | ISO 8601 |
| `updated_at` | TEXT NOT NULL | ISO 8601 |
| `transcript_completed_at` | TEXT | |
| `summary_completed_at` | TEXT | |

**인덱스:** `idx_jobs_source_type`, `idx_jobs_status`, `idx_jobs_created_at`

---

### 3-2. `job_artifacts` — 단계별 산출물 (종류당 1행)

| 컬럼 | 타입 | 설명 |
| --- | --- | --- |
| `id` | INTEGER PK AUTOINCREMENT | |
| `job_id` | TEXT NOT NULL FK → jobs.id | |
| `artifact_kind` | TEXT NOT NULL | 아래 enum |
| `storage_path` | TEXT | `storage/` 기준 상대 또는 절대 경로 |
| `content_text` | TEXT | transcript, dialogue 등 (조회·미리보기용) |
| `content_json` | TEXT | summary JSON 문자열 |
| `mime_type` | TEXT | 예: `audio/mp4`, `application/json` |
| `size_bytes` | INTEGER | |
| `created_at` | TEXT NOT NULL | 최초 생성 |
| `updated_at` | TEXT NOT NULL | 재요약·재생성 시 갱신 |

**UNIQUE:** `(job_id, artifact_kind)` — 같은 job에 transcript 2개 X, summary 재생성 시 **UPDATE**.

#### `artifact_kind` 값

| kind | 생성 시점 | content_text | content_json | storage |
| --- | --- | --- | --- | --- |
| `original_audio` | 업로드/녹음 직후 | — | — | uploads/ |
| `extracted_audio` | 영상 전사 직전 (1회) | — | — | audio/{job_id}.mp3 |
| `transcript` | transcribe 완료 | ✅ 전체 텍스트 | — | transcripts/*.txt |
| `dialogue` | transcribe (화자 구분) | ✅ 화자별 대화 | — | transcripts/*_dialogue.txt |
| `summary` | summarize 완료 | — | ✅ 요약·결정·할일·담당자 | summaries/*.json |
| `document_docx` | (선택) 문서 API 최초 생성 | — | — | documents/*.docx |
| `document_pptx` | (선택) | — | — | documents/*.pptx |
| `document_hwp` | (선택) | — | — | documents/*.hwp |
| `document_hwpx` | (선택) | — | — | documents/*.hwpx |

> **문서 kind:** 다운로드 **클릭마다 INSERT 하지 않음**. 필요 시 API가 생성할 때 **1행만 유지·덮어쓰기**.  
> MVP에서는 문서 kind 없이 **요청 시 생성 → 스트리밍 응답 → 로컬 저장만** 해도 됨.

**인덱스:** `idx_artifacts_job_id`, UNIQUE `(job_id, artifact_kind)`

---

## 4. SQL DDL (초안)

```sql
-- backend/storage/jobs.db

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS jobs (
    id                      TEXT PRIMARY KEY,
    source_type             TEXT NOT NULL CHECK (source_type IN ('file_upload', 'browser_record')),
    status                  TEXT NOT NULL DEFAULT 'uploaded',
    original_filename       TEXT NOT NULL,
    summary_type            TEXT,
    summary_model           TEXT,
    recording_duration_sec  INTEGER,
    error_message           TEXT,
    created_at              TEXT NOT NULL,
    updated_at              TEXT NOT NULL,
    transcript_completed_at TEXT,
    summary_completed_at    TEXT
);

CREATE INDEX IF NOT EXISTS idx_jobs_source_type ON jobs (source_type);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs (status);
CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs (created_at DESC);

CREATE TABLE IF NOT EXISTS job_artifacts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id        TEXT NOT NULL REFERENCES jobs (id) ON DELETE CASCADE,
    artifact_kind TEXT NOT NULL,
    storage_path  TEXT,
    content_text  TEXT,
    content_json  TEXT,
    mime_type     TEXT,
    size_bytes    INTEGER,
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL,
    UNIQUE (job_id, artifact_kind)
);

CREATE INDEX IF NOT EXISTS idx_artifacts_job_id ON job_artifacts (job_id);
```

---

## 5. 생명주기 (언제 DB에 쓰는가)

```
[1] POST /api/upload
    → INSERT jobs (source_type, original_filename, status=uploaded)
    → INSERT job_artifacts (original_audio, storage_path)

[2] POST /api/jobs/{id}/transcribe
    → UPDATE jobs.status
    → UPSERT job_artifacts (transcript, dialogue)

[3] POST /api/jobs/{id}/summarize
    → UPDATE jobs (summary_type, summary_model, status=completed)
    → UPSERT job_artifacts (summary, content_json)

[4] GET /api/jobs/{id}/download?format=docx
    → (선택) UPSERT document_docx 1행 — 캐시용, 클릭 횟수와 무관
    → FileResponse / Blob → 사용자 로컬 저장  ← DB INSERT 없음
```

---

## 6. 기존 코드와의 매핑

| 현재 | DB 도입 후 |
| --- | --- |
| `JOB_STORE` (메모리 dict) | `jobs` + `job_artifacts` |
| `create_job()` | `INSERT jobs` + `original_audio` artifact |
| `save_job_transcript()` | `UPSERT transcript`, `UPSERT dialogue` |
| `save_job_summary()` | `UPSERT summary` + `UPDATE jobs` |
| `load_job_from_disk()` | `SELECT` jobs + artifacts (폴백으로 storage 스캔 유지 가능) |
| 프론트 `recording_${ts}.webm` | `source_type = browser_record` |

---

## 7. 구현 체크리스트 (다음 단계)

- [x] SQLAlchemy 모델 (`app/db/models.py`, `app/db/session.py`)
- [x] `job_store.py` → DB 레이어로 교체 (기존 API dict 호환 유지)
- [x] upload API: `source_type` 전달 (프론트: 첨부 vs 녹음)
- [x] `GET /api/jobs` 목록 API (source_type 필터)
- [x] 결과 목록·상세 페이지 (`/jobs`, `/jobs/[jobId]`)
- [x] `.gitignore`에 `*.db`

---

## 8. 의도적으로 하지 않는 것 (MVP)

- 다운로드 클릭마다 DB/파일 추가
- 음성·문서 BLOB을 SQLite 안에 저장 (용량·속도)
- 사용자 인증·멀티 테넌트
- PostgreSQL (필요 시 Phase 10+)
