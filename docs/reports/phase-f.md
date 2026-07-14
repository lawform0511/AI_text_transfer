# Phase F — 문서(PDF·DOCX) 읽기 · 다중 업로드 보고서

> **상태:** 구현 완료 (Phase F)  
> **선행:** [Phase A](../ROADMAP_LEGAL_CONTROL.md) — `legal_scenario` 요약  
> **다음:** 스캔 PDF OCR, HWP/HWPX 읽기 (별도 Phase)

---

## 1. 목적

메인 화면 **1번 파일 선택**에 **PDF·DOCX 문서**를 추가한다.  
분쟁·소송 관련 자료를 **최대 10개**까지 한 번에 올려 텍스트를 추출하고, 사용자가 고른 요약 방식(기본/회의록/결정/발표/**법률 시나리오**)으로 결과를 만든다.

- 음성·영상 파이프라인은 **그대로 유지** (단일 파일)
- 문서는 **별도 `source_type`** 과 **추출(extract)** 단계 사용
- 추출 결과는 기존 `transcript` 슬롯에 저장 → 요약·다운로드·관제 재사용

---

## 2. 확정 사항 (이번 Phase)

| 항목 | 결정 |
| --- | --- |
| **지원 형식** | **PDF, DOCX만** |
| **파일 개수** | **1~10개** (한 Job = 문서 묶음 1건) |
| **요약 방식** | **사용자 선택** (자동 `legal_scenario` 강제 없음) |
| **혼합 업로드** | 음성·영상과 문서 **동시 선택 불가** |
| **HWP/HWPX** | **미포함** (Windows·한글 의존, Render 리눅스 제약) |
| **스캔 PDF OCR** | **미포함** (텍스트 레이어 없으면 추출 실패 안내) |

---

## 3. 데이터 모델

기존 `jobs` + `job_artifacts` 재사용. **DB 스키마 변경 없음.**

```
jobs
  source_type = document_upload   ← 신규
  original_filename = "계약서.pdf 외 2건"  (표시용)

job_artifacts
  input_documents   ← JSON: 파일 목록·경로·크기 (신규 artifact_kind)
  transcript        ← 모든 문서 추출 텍스트 합본 (기존과 동일)
  summary           ← 기존과 동일
```

### `input_documents` JSON 예시

```json
{
  "file_count": 3,
  "total_size_bytes": 1048576,
  "files": [
    {
      "seq": 1,
      "original_filename": "계약서.pdf",
      "saved_filename": "a1b2.pdf",
      "storage_path": "storage/uploads/{job_id}/a1b2.pdf",
      "extension": ".pdf",
      "size_bytes": 512000,
      "content_type": "application/pdf"
    }
  ]
}
```

파일 저장: `backend/storage/uploads/{job_id}/`

---

## 4. API

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| `POST` | `/api/upload/documents` | PDF·DOCX **1~10개** 업로드 → Job 생성 |
| `POST` | `/api/jobs/{id}/extract` | 문서 텍스트 추출 → `transcript` 저장 |
| `POST` | `/api/jobs/{id}/summarize` | 기존과 동일 (추출 후 실행) |

### 문서 업로드 (`POST /api/upload/documents`)

- `multipart/form-data`: `files` (동일 필드명, 최대 10개)
- 확장자: `.pdf`, `.docx` 만
- 파일당·묶음 합계 용량: 기존 `MAX_FILE_SIZE`(200MB) 규칙 적용
- 응답: `{ message, job }`

### 추출 (`POST /api/jobs/{id}/extract`)

- `source_type === document_upload` 만 허용
- 각 파일 추출 후 구분 헤더로 합침:

  ```
  ===== 문서 1/3: 계약서.pdf =====
  [p.1]
  ...
  ```

- 상태: `transcribing` → `transcribed` (기존 status 재사용, UI에서 「추출」로 표시)
- 화자 구분(dialogue): **문서 Job은 생략**

---

## 5. 사용자 흐름

```
1. 메인 「1. 파일 선택」에서 PDF·DOCX 1~10개 선택
2. 「2. 요약 방식 선택」에서 원하는 타입 선택 (legal_scenario 포함)
3. 「변환 시작」
   → 업로드 → 텍스트 추출 → 요약 → 결과·다운로드
4. (선택) 추출된 텍스트로 요약만 다시 생성 — 기존과 동일
```

음성·영상은 기존과 같이 **단일 파일** + `transcribe` 경로.

---

## 6. 법률 시나리오 (`legal_scenario`)

- 입력이 `document_upload`이면 프롬프트에 **「문서 원문·페이지 인용」** 규칙 적용
- `evidence_quote`는 추출 텍스트( `[p.N]` 구간 포함)에서 발췌
- 면책·환각 금지 규칙은 Phase C와 동일

---

## 7. 화면 변경

| 영역 | 변경 |
| --- | --- |
| 1번 섹션 제목 | 「파일 선택 (음성·영상·문서)」 |
| file input | `multiple`, `.pdf,.docx` 추가 |
| 선택 목록 | 문서 다중 시 파일별 제거 버튼 |
| 진행 표시 | `document_upload`일 때 「텍스트 추출」 |
| 혼합 선택 | 즉시 오류 메시지 |

---

## 8. 제한·주의

- **스캔 PDF**: 텍스트 레이어 없으면 추출 실패 — OCR은 후속 Phase
- **긴 문서**: GPT 토큰 한도 — 추후 청크 요약 검토
- **민감정보**: 분쟁 자료 저장·Render 디스크 정책은 Phase E와 연계
- **관제**: 문서 Job도 `/admin`에서 `transcript`·`legal_scenario` 확인 가능

---

## 9. 관련 파일

| 영역 | 파일 |
| --- | --- |
| 보고 | `docs/reports/phase-f.md` (이 문서) |
| 추출 | `backend/app/services/document_extraction_service.py` |
| 업로드 | `backend/app/routers/upload.py` |
| 추출 API | `backend/app/routers/extract.py` |
| Job | `backend/app/services/job_store.py` |
| 법률 | `backend/app/services/legal_scenario_service.py` |
| UI | `frontend/src/app/page.tsx`, `frontend/src/lib/media.ts` |

---

## 10. 변경 이력

| 날짜 | 내용 |
| --- | --- |
| 2026-07-13 | Phase F 확정 — PDF·DOCX, 최대 10개, 요약 사용자 선택 |
| 2026-07-13 | PDF 스캔본 OCR (Tesseract) 지원 |
