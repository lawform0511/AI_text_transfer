# Development Log

## 2026-07-31 (DOCX 워터마크)

- `docx_watermark.py` — 헤더 VML 대각선 워터마크
- 법률 DOCX 기본: `본 문서는 AI수집 자료이며 법률문서로 사용할 수 없습니다`
- `DOCX_WATERMARK_TEXT`로 문구 변경, `off`면 비활성
- `legal_case_report_docx` / `document_service.build_docx` 연동

---

## 2026-07-31 (육하원칙 서술 강제)

- 핵심원인·쟁점·권고전략·실무코멘트가 한 문장으로 끝나던 문제 대응
- `six_w.py` — 누가/언제/어디서/무엇을/왜/어떻게 템플릿 확장
- `content_service`·`validate`·`density_enrich`·DOCX 불릿 멀티라인 렌더
- `.cursor/rules/legal-report.mdc` R9 추가

---

## 2026-07-31 (법률 보고서 밀도 — 목표 DOCX 수준)

목표: `넥스티엘_C1상가_분양_허위고지_사건_시나리오_보고서.docx` 수준의 분량·인용·4주체·불리판례·절차표.

- `law_library` — 2025다219673(불리)·2005다5812·2004다48515 및 표시광고·민법·건축물분양 조문 확장
- `content_service` — 12000자급 밀도 강제, 인용은행·모순/패턴 우선 주입
- `density_enrich` — LLM이 얇게 나와도 ledger/law로 원인·쟁점콜아웃·구제경로·6 Step·8단계표 보강
- `validate` — 불리선례·원문인용부호·쟁점6+·구제6+ 등 상향
- DOCX — site/sources 표지, opponent_intro, citation_title 콜아웃, Step grid, 선택지 표

---

## 2026-07-31 (법률 5단계 파이프라인 — 설계서 반영)

`CURSOR_프롬프트_설계서.md` 기준으로 1-pass 법률 요약을 폐기하고 단계 분리.

- `.cursor/rules/legal-report.mdc` — R1~R8 alwaysApply
- `backend/app/services/legal_pipeline/`
  - Stage0 `ingest_gate` — 200자 미만 중단 (`LEGAL_MIN_SOURCE_CHARS`)
  - Stage1 `ledger_service` — 원문 인용·성질·모순·패턴 (법률 판단 금지, 청크 병합)
  - Stage2 `law_service` + `law_library` — 카탈로그만 인용(사건번호 창작 금지), 불리 선례 강제
  - Stage3 `content_service` — ledger+law만으로 case_report
  - Stage4 `validate` — 금지어·조문·분량·동어반복 등, 실패 시 1회 재작성
- `generate_legal_scenario_summary` → `run_legal_report_pipeline`
- env: `OPENAI_LEGAL_MODEL`, `LEGAL_REPORT_STRICT`
- 한계: Stage2 웹 검색 미연동(카탈로그). 법률 요약은 LLM 다중 호출이라 수 분 소요.

---

## 2026-07-31 (법률 DOCX — 4부 보고서 형식)

- `legal_case_report_docx.py` — 제1~4부 고정 형식 DOCX (남색 표·콜아웃·맑은 고딕)
- `legal_case_report_mapper.py` — GPT `case_report` + dispute_intake 정규화
- `legal_scenario_service` — case_report 스키마·프롬프트, OCR 인용 fuzzy, max_tokens 16000
- `build_docx` — legal_scenario 시 4부 보고서 생성기로 전환
- 참고: 카톡 캡처 스캔 PDF OCR 품질은 Vision/Tesseract 한계 — 텍스트 PDF·정리본을 우선

---

## 2026-07-31 (인수인계 문서)

- `HANDOVER.md`를 **프로젝트 루트**에 작성
- 개인 GitHub·Render는 인수 대상 제외 → 로컬 코드 전달 + 차임자가 회사 계정으로 신규 셋업
- `docs/HANDOVER.md` 제거, README·AGENTS·TODO 링크 수정

---

## 2026-07-30 (요약 품질 — 모델 업그레이드 + 프롬프트)

### 모델 분리

- `get_summary_model()` 추가 — 기본 `gpt-4o` (`OPENAI_SUMMARY_MODEL`)
- `get_chat_model()` — 화자 분리·OCR 등 경량 작업은 `gpt-4o-mini` 유지
- `render.yaml` / `.env.example`에 `OPENAI_SUMMARY_MODEL=gpt-4o` 반영

### 프롬프트

- `summary_service.py` — 한국어 system 규칙 + basic/meeting/decision/presentation 상세 지시
- 문서(`document`) vs 전사(`transcript`) 모드별 추가 규칙
- `max_tokens=4096`, timeout 180초
- `legal_scenario_service.py` — 요약 모델 사용, 한국어 system, `max_tokens=8192`

### 다음

- 긴 문서 Map-Reduce, 법률 인용 fuzzy 검증

---

## 2026-07-14 (코드 정리 · 전사 비동기 · UX 개선)

### 코드 정리

- 삭제: `PresentationTemplateView.tsx`, `test_phase_bc.py`, `test_phase_d.py`, `test_scan.pdf`
- 삭제: `get_segment_by_job_id`, `transition_review_status`, `is_supported_document`, `is_supported_audio`, `_doc_title` alias
- 제거: 미사용 `generating_documents` Job 상태 (백엔드·프론트)
- 공통화: `job_async_utils.py` (stale transcribing 판별)

### 전사 비동기

- `transcription_runner.py` — Whisper 전사 BackgroundTasks 실행
- `transcribe.py` — 즉시 응답 + `accepted` 플래그 (extract와 동일 패턴)
- 프론트 — 음성·영상도 `apiDirectUrl` + `pollJobUntil` 폴링

### UX 개선

- HWP/PPTX 다운로드 시 형식별 진행 문구 (`DOWNLOAD_LOADING_LABELS`)
- HWP/PPTX 다운로드 `apiDirectUrl` (프록시 타임아웃 방지)
- `pollJobUntil` 실패·타임아웃 메시지 커스터마이즈

---

## 2026-07-14 (PPT — Job 연동 · python-pptx · 디자인 커스터)

### 작업

- `pptx_service.py` — 연녹·회색 템플릿, 도형(사각·원), Job 요약 데이터 기반 슬라이드 생성
- `pptx_theme.py` + `storage/assets/pptx/theme.json` — 색상·폰트·장식·이미지 에셋 설정
- `document_service.build_pptx` → `pptx_service` 위임
- 프론트 `mapJobToPresentationDeck` + `DeckViewer` / `DeckSlideView`
- `/jobs/{id}/presentation` — Job PPT 미리보기 + PPTX 다운로드 링크
- 작업 상세 `JobResultPanel` — 「PPT 미리보기 열기」 버튼
- 이미지 커스터: `logo.png`, `title-watermark.png`, `toc-sidebar.png` (백엔드·프론트 각각)

### 데모

- `/presentation-template` — PDF 레이아웃 기반 샘플 덱

---

## 2026-07-13 (문서 OCR 추출 — 프록시 타임아웃·비동기 처리)

### 문제

- Next.js dev 프록시가 3분 OCR 동안 `socket hang up` → 클라이언트에 `Internal Server Error (HTTP 500)`
- 백엔드는 추출 완료(`transcribed`)인데 프론트만 실패하는 경우 발생

### 해결

- `POST /api/jobs/{id}/extract` → `BackgroundTasks` 비동기 실행 (`document_extract_runner.py`)
- 프론트 `pollJobUntil` — 2.5초 간격 상태 폴링 (최대 20분)
- 장시간 API는 `apiDirectUrl`로 `:8000` 직접 호출 (프록시 우회)
- `readJsonResponse` — plain-text 500도 사용자 메시지로 표시

### DOCX 법률 시나리오 출력 개선

- `부록: 전체 전사` 제거 (`document_upload`는 원본 PDF/DOCX가 있으므로)
- 불릿(•) → 문장형 서술 단락으로 변환 (`document_service.py`)
- `legal_scenario` GPT 프롬프트에 DOCX 문장형 작성 규칙 추가

---

## 2026-07-13 (Phase F — PDF·DOCX 문서 읽기 · 다중 업로드)

### 작업

- `document_extraction_service.py` — PDF(PyMuPDF)·DOCX(python-docx) 텍스트 추출
- `POST /api/upload/documents` — PDF·DOCX 최대 10개, `source_type=document_upload`
- `POST /api/jobs/{id}/extract` — 다중 문서 합본 → `transcript`
- `job_store.create_document_job` — `input_documents` artifact JSON
- `legal_scenario_service` — 문서 입력 모드 프롬프트·페이지 인용 규칙
- 프론트 메인 — 다중 문서 선택, 추출→요약, 요약 방식 사용자 선택
- [`docs/reports/phase-f.md`](docs/reports/phase-f.md)

### 후속 (같은 날)

- 분쟁용 `legal_scenario` 프롬프트 강화 — 당사자·쟁점·A/B/C 시나리오·문서 간 상충 규칙
- Windows `pip` 차단 대응 — README에 `python -m pip`·`backend/` 경로 안내

---

### 작업

- 미사용 코드 제거: `document_service._add_dialogue`, `media_service.ensure_transcription_source_by_id`, `session_service` dead constants, `api.ts` `usesSameOriginApiProxy`
- 업로드 설정 공통화: `upload_config.py` ← `upload.py` / `sessions.py`
- 통합 테스트: `scripts/test_integration.py` (`--phase bc|d|all`), 기존 `test_phase_*.py`는 래퍼 유지
- Phase 보고서 → `docs/reports/phase-{b,c,d}.md` 이동 및 참조 갱신
- `backend/storage/{uploads,transcripts,summaries,documents}/.gitkeep` 추가
- 스크린샷 README에서 삭제된 `capture-screenshots.ps1` 참조 제거

---

## 2026-07-07 (Phase D — 검수·발송)

### 작업

- 검수 전이 규칙 `review_workflow.py`
- `delivery_service.py` — 초안 편집·발송·`/api/deliveries`
- Job `delivery_blocked` / `approved_delivery` artifact
- 프론트: `/admin` 편집기·발송, `/results` 받은 결과
- `scripts/test_integration.py` (Phase D 포함) 통합 테스트
- [`docs/reports/phase-d.md`](docs/reports/phase-d.md)

---

## 2026-07-07 (Phase C — 관제 대시보드)

### 작업

- `/api/admin/*` — 세션·구간 목록/상세, 검수 상태, 오디오 스트리밍
- 프론트 `/admin` — 목록·타임라인·구간 상세 (기본 UI)
- `legal_scenario_service.py` — 상담기록형 스키마·문체·근거 규칙 구체화
- 루트 보고서 [`docs/reports/phase-c.md`](docs/reports/phase-c.md)

→ [`docs/ROADMAP_LEGAL_CONTROL.md`](docs/ROADMAP_LEGAL_CONTROL.md)

---

## 2026-07-07 (Phase B — 세션·30분 구간)

### 작업

- `MeetingSession`, `MeetingSegment` DB 모델 + `session_service.py`
- API: `POST/GET /api/sessions`, 구간 업로드, 세션 종료
- 프론트: `/sessions`, `/sessions/record`, `/sessions/[id]`, 네비 「세션 녹음」
- 30분 자동 분할 + 구간 종료 시 업로드 (청크 방식은 추후)
- 보고서 [`docs/reports/phase-b.md`](docs/reports/phase-b.md)

→ [`docs/ROADMAP_LEGAL_CONTROL.md`](docs/ROADMAP_LEGAL_CONTROL.md)

---

## 2026-07-07 (Phase A — 법률 시나리오 요약)

### 작업

- `legal_scenario` 요약 타입 추가 (`legal_scenario_service.py`)
- 전사 인용 필수·인용 불일치 경고·temperature 0.1
- 면책 UI + DOCX/PPTX/HWPX 법률 전용 서식
- 프론트: 사실/추측/면책 섹션 분리 미리보기

→ [`docs/ROADMAP_LEGAL_CONTROL.md`](docs/ROADMAP_LEGAL_CONTROL.md)

---

## 2026-07-06 (Render 전환)

### 진행 단계

Phase 9 — Render 웹앱 배포 (Railway·Docker 제거)

### 작업

- `render.yaml` Blueprint, [`docs/CLOUD_DEPLOY.md`](docs/CLOUD_DEPLOY.md)
- Railway 파일·문서 삭제 (`railway.toml`, `RAILWAY.md`)
- Render CORS, `onrender.com` API 프록시

---

## 2026-07-06 (Railway — deprecated, 삭제됨)

Docker·Railway 설정은 Render로 대체되어 제거됨.

---

## 2026-06-23

### 진행 단계

Phase 0 - 프로젝트 폴더 생성 및 기록 체계 구축

### 오늘 진행한 작업

- 프로젝트 이름을 AI_text_transfer로 확정
- 웹 기반 AI 텍스트 변환 및 문서 생성 프로그램으로 개발 방향 결정
- 초기 MVP 기능 범위 정의
- 프로젝트 기본 폴더 구조 설계
- README.md, TODO.md, DEVELOPMENT_LOG.md, PORTFOLIO.md, AGENTS.md 파일 관리 방식 결정

### 프로젝트 목표

음성 파일을 업로드하면 AI가 텍스트로 변환하고, 요약, 결정사항, 할 일, 담당자를 추출한 뒤 DOCX, PPTX, 향후 HWPX/HWP 문서로 다운로드할 수 있는 웹 기반 프로그램을 개발한다.

### 현재 결정한 기술 방향

- 프론트엔드: Next.js + TypeScript + Tailwind CSS
- 백엔드: Python FastAPI
- 음성 텍스트 변환: Speech-to-Text API
- 요약 및 정보 추출: AI 요약 모델
- 문서 생성: python-docx, python-pptx
- HWPX/HWP는 후속 단계에서 검토

### 추가 작업

* AI_text_transfer 프로젝트의 Phase 0 작업을 완료했다.
* README.md, TODO.md, DEVELOPMENT_LOG.md, PORTFOLIO.md, AGENTS.md 파일을 생성하고 초기 내용을 작성했다.
* 프론트엔드 개발을 위해 Next.js 프로젝트를 frontend 폴더에 생성했다.
* TypeScript, Tailwind CSS, ESLint, App Router 기반으로 프론트엔드 환경을 구성했다.
* `npm run dev` 명령어로 프론트엔드 개발 서버 실행을 확인했다.
* 루트 `.gitignore` 파일을 생성하여 환경변수, node_modules, 빌드 파일, 로컬 저장 파일이 Git에 올라가지 않도록 설정했다.


### FastAPI 백엔드 기본 서버 생성

* `backend` 폴더를 생성했다.
* Python 가상환경 `.venv`를 생성했다.
* FastAPI와 실행에 필요한 표준 패키지를 설치했다.
* `requirements.txt` 파일을 생성하여 백엔드 의존성을 기록했다.
* `app/main.py` 파일을 생성하고 기본 FastAPI 앱을 작성했다.
* Next.js 프론트엔드와 통신할 수 있도록 CORS 설정을 추가했다.
* `/` API와 `/health` API를 생성했다.
* `fastapi dev app/main.py` 명령어로 백엔드 서버 실행을 확인했다.
* `http://localhost:8000`에서 기본 응답을 확인했다.
* `http://localhost:8000/docs`에서 FastAPI 자동 문서 페이지를 확인했다.

### 프론트엔드-백엔드 연결 테스트

- `frontend/.env.local` 파일을 생성하고 `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` 환경변수를 설정했다.
- Next.js 메인 페이지에서 FastAPI 백엔드의 `/health` API를 호출하는 테스트 버튼을 구현했다.
- 백엔드 연결 성공 시 `status`와 `service` 값을 화면에 표시하도록 구성했다.

### 프론트엔드 환경변수 인식 문제 해결

프론트엔드에서 백엔드 `/health` API를 호출하는 과정에서 `NEXT_PUBLIC_API_BASE_URL` 환경변수가 인식되지 않는 문제가 발생했다.

원인 확인 항목:
- `.env.local` 파일이 `frontend` 폴더 내부에 있는지 확인
- 파일명이 `.env.local.txt`로 저장되지 않았는지 확인
- 환경변수명에 `NEXT_PUBLIC_` 접두사가 있는지 확인
- `.env.local` 생성 후 Next.js 개발 서버를 재시작했는지 확인

해결 방향:
- `frontend/.env.local` 파일을 정확한 위치에 생성
- `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` 설정
- 프론트엔드 개발 서버를 재시작하여 환경변수 반영


### Phase 1 완료

- Next.js 프론트엔드 프로젝트를 생성했다.
- Windows 환경에서 Turbopack native binding 차단 문제가 발생하여 Webpack 모드로 변경했다.
- FastAPI 백엔드 기본 서버를 생성했다.
- `/`와 `/health` API를 구현했다.
- 프론트엔드에서 백엔드 `/health` API를 호출하여 연결을 확인했다.
- 환경변수 `NEXT_PUBLIC_API_BASE_URL`을 설정했다.

### 다음 작업

Phase 2에서는 메인 화면, 파일 업로드 UI, 요약 방식 선택 UI, 결과 화면 구조를 구현한다.

### Phase 2 — 프론트엔드 기본 화면

- `frontend/src/app/page.tsx`에 대시보드 형태의 메인 화면을 구현했다.
- 음성 파일 선택 UI, 요약 방식 4종, 다운로드 형식(DOCX/PPTX/HWPX·HWP 준비중) 선택 UI를 추가했다.
- 변환 진행 상태 5단계, 결과 미리보기(전체 텍스트·요약·결정사항·할 일·담당자) 영역을 구성했다.
- 백엔드 `/health` 연결 테스트는 화면 하단 개발자 확인 영역으로 축소 유지했다.
- 실제 파일 업로드·변환 API는 아직 연결하지 않았다.


### Phase 2-1 프론트엔드 기본 화면 구현

- AI_text_transfer 메인 화면을 구성했다.
- 음성 파일을 선택할 수 있는 파일 업로드 UI를 구현했다.
- 요약 방식 선택 UI를 구현했다.
  - 기본 요약
  - 회의록 형식
  - 결정사항/할일 중심
  - 발표자료 형식
- 다운로드 형식 선택 UI를 구현했다.
  - DOCX
  - PPTX
  - HWPX 준비중
  - HWP 준비중
- 변환 진행 상태 영역을 구성했다.
- 결과 미리보기 영역을 구성했다.
  - 전체 텍스트
  - 요약
  - 결정사항
  - 할 일
  - 담당자
- 기존 백엔드 `/health` 연결 테스트 기능을 개발자 확인 영역으로 유지했다.
- localhost:3000 화면에서 백엔드 `/health` API 연결 성공을 확인했다.

### Phase 3-1 파일 업로드 API 구현

- FastAPI 백엔드에 `app/routers` 구조를 추가했다.
- `upload.py` 라우터 파일을 생성했다.
- `POST /api/upload` API를 구현했다.
- 업로드 가능한 파일 형식을 mp3, wav, m4a, mp4, webm으로 제한했다.
- 업로드 파일 최대 크기를 200MB로 제한했다.
- 업로드된 파일을 `backend/storage/uploads` 폴더에 저장하도록 구성했다.
- FastAPI `/docs` 화면에서 파일 업로드 테스트를 진행했다.
- 업로드 성공 시 원본 파일명, 저장 파일명, 파일 크기, 저장 경로를 JSON으로 반환하도록 구현했다.

### 현재 상태

- 백엔드 기본 API 구성 완료
- 파일 업로드 API 구현 완료
- 작업 상태 관리(job) 연결 완료
- Speech-to-Text API 연동 및 프론트 화면 연결 완료
- 다음 작업은 AI 요약 및 정보 추출(Phase 5)이다.

### Phase 5 — GPT API 요약 연동

- `openai_client.py`를 추가해 OpenAI API 호출(Whisper, Chat Completions)을 공통 처리했다.
- Whisper(`whisper-1`)로 음성 텍스트 변환, GPT(`gpt-4o-mini`)로 요약·결정·할일·담당자 추출을 구현했다.
- `POST /api/jobs/{job_id}/summarize` API를 추가했다.
- 프론트엔드에서 업로드 → 변환 → GPT 요약까지 한 번에 실행되도록 연결했다.

### Phase 3-2 작업 상태 관리 + Phase 4 STT 연동

- `job_store.py` 변수명 버그를 수정하고 `transcribed` 상태를 추가했다.
- 업로드 API가 job을 생성하고 `job_id`를 반환하도록 다시 연결했다.
- `POST /api/jobs/{job_id}/transcribe` API로 OpenAI STT를 호출하도록 구성했다.
- 변환된 텍스트를 job과 `backend/storage/transcripts` 파일에 저장한다.
- 프론트엔드에서 업로드 → 텍스트 변환 → 전체 텍스트 미리보기까지 한 번에 동작하도록 연결했다.
- `openai` 패키지를 requirements.txt에 추가했다.

### 오디오 형식 오류(Invalid file format) 해결

- 증상: 업로드는 성공(200)하는데 변환에서 500이 나며 "Invalid file format" 오류가 발생했다.
- 원인: 확장자만 `.m4a`이고 실제 컨테이너 브랜드가 `3gp4`(3GPP)인 파일이라 OpenAI Whisper가 거부했다. 공식 OpenAI SDK로도 동일하게 실패해 코드가 아닌 파일 형식 문제임을 확인했다.
- 최적화: 지원 형식 목록을 `transcription_service.SUPPORTED_AUDIO_FORMATS` 한 곳으로 통합하고, 업로드 허용 형식(`upload.py`)과 프론트 `accept`를 이 기준에 맞췄다.
- 해결: `imageio-ffmpeg`(pip로 ffmpeg 바이너리 동봉)를 추가하고, 변환 전에 항상 16kHz 모노 mp3로 재인코딩하도록 `audio_converter.py`를 만들었다. 이로써 컨테이너 문제를 근본 해결하고 Whisper의 25MB 제한도 완화했다.
- 검증: 문제의 `3gp4` 파일로 변환 테스트를 재실행해 1,574자 한글 전사가 정상 반환되는 것을 확인했다.

### 화자 구분(GPT 추정) 추가

- Whisper는 화자 정보를 제공하지 않아, 별도 STT 교체 없이 GPT로 문맥 기반 화자 추정을 적용했다(무료 범위, 참고용).
- `speaker_service.separate_speakers()`가 전사 텍스트를 '화자 1 / 화자 2 ...' 대화 형태로 나눈다.
- 변환(transcribe) 단계에서 best-effort로 실행되며, 화자 분리가 실패해도 전사 결과는 유지된다.
- 결과는 job의 `dialogue` 필드와 `storage/transcripts/{job_id}_dialogue.txt`에 저장하고, 프론트 "화자별 대화" 영역에 표시한다.
- 한계: 실제 음성 분석이 아니라 대화 문맥 추정이라 화자가 뒤바뀔 수 있다. 정확한 화자 구분이 필요하면 AssemblyAI/Deepgram 등 화자 구분 STT로 교체해야 한다.

### Phase 6-7 — 문서 생성(DOCX/PPTX) 및 다운로드

- `python-docx`, `python-pptx`를 추가하고 `document_service.py`를 작성했다.
- 요약·결정사항·할일·담당자·화자별 대화·전체 텍스트로 DOCX를, 제목/요약/결정/할일/담당자 슬라이드로 PPTX를 생성한다. (한글 폰트 Malgun Gothic 적용)
- `GET /api/jobs/{job_id}/download?format=docx|pptx` API를 추가해 생성 문서를 내려받는다. 파일은 `storage/documents/{job_id}.{ext}`에 저장된다.
- 프론트엔드 "문서 다운로드" 버튼을 활성화해, 변환 완료 후 선택한 형식(DOCX/PPTX)으로 다운로드되도록 연결했다.
- 실제 전사/요약 데이터로 DOCX(69문단)·PPTX(5슬라이드) 생성을 검증했다.

### 긴 파일 처리 — Whisper 25MB 제한 대응

- 문제: Whisper는 파일당 25MB 제한이 있어, 64kbps mp3 기준 약 52분을 넘는 녹음은 변환이 실패한다.
- 해결: `audio_converter.split_audio()`를 추가해 변환된 mp3가 24MB를 넘으면 ffmpeg로 10분 단위 조각으로 나눈다(재인코딩 없이 `-c copy`로 빠르게).
- `transcription_service`는 조각별로 각각 Whisper에 보낸 뒤 결과 텍스트를 이어 붙인다. 임시 조각 파일은 사용 후 모두 삭제한다.
- 검증: 3.5분 파일을 60초 단위로 강제 분할(4조각)해 각각 변환 후 합쳐 1,415자가 정상 반환되는 것을 확인했다.
- 트레이드오프: 조각 경계에서 단어 일부가 누락될 수 있으나 장시간 녹음 처리 안정성을 우선했다.

### 다운로드 "작업 정보를 찾을 수 없습니다" 해결

- 원인: job은 메모리(`JOB_STORE`)에만 있어, 서버 재시작 시 사라진다. 이후 예전 job_id로 다운로드하면 404가 났다.
- 해결(DB 미사용): `job_store.load_job_from_disk()`를 추가해, 메모리에 없으면 이미 저장된 transcript/dialogue/summary 파일로 job을 복원한다. 다운로드 API가 `get_job() or load_job_from_disk()`로 동작한다.
- 효과: 서버를 껐다 켜도 저장된 결과를 다운로드할 수 있다. (원본 파일명은 요약 파일에 없어 복원 시 result.docx로 저장됨 — DB 도입 시 개선 예정)

### 다운로드 완료 알림 + 재요약 기능

- 다운로드: `window.open` 대신 fetch로 파일(blob)을 직접 받아 저장하고, 완료 시 "다운로드 완료: 파일명" 메시지를 표시한다. 파일명은 원본 이름을 그대로 사용하고, 진행 중/실패 상태도 UI로 표시한다.
- 재요약: 이미 변환된 전사 텍스트로 요약만 다시 만드는 "선택한 방식으로 다시 요약" 버튼을 추가했다. Whisper 재변환 없이 `POST /summarize`만 호출해 비용·시간을 아낀다.
- 요약 엔드포인트에도 디스크 복원 폴백(`load_job_from_disk`)을 적용해 서버 재시작 후에도 재요약이 가능하다.
- 검증: 디스크에서 복원한 job으로 basic → meeting 재요약이 Whisper 호출 없이 정상 동작함을 확인했다.

### 실시간 녹음 기능 추가 (프론트엔드)

- 브라우저 `MediaRecorder` API로 마이크 녹음을 지원한다. "녹음 시작 / 정지" 버튼과 녹음 시간 타이머를 추가했다.
- 녹음을 정지하면 녹음 데이터(Blob)를 `recording_<타임스탬프>.webm` 파일로 만들어 기존 업로드 파일과 동일하게 처리한다. 이후 "변환 시작"을 누르면 기존 파이프라인(업로드→변환→요약)을 그대로 탄다.
- 브라우저가 지원하는 형식(webm/mp4/ogg)을 자동 선택하며, 확장자도 그에 맞춰 붙인다. 백엔드는 수정 없이 ffmpeg 변환 단계에서 mp3로 재인코딩해 처리한다.
- 제약: 마이크 접근(getUserMedia)은 브라우저 보안 정책상 localhost 또는 https에서만 동작한다. IP(http) 접속 시 차단되며, UI에 안내 문구와 오류 메시지를 표시한다.
- 컴포넌트 unmount 시 타이머와 마이크 스트림을 정리해 자원 누수를 막았다.

### 문서 디자인 개선 + UX 정리 + 포트폴리오 정리

- 문서 서식: DOCX의 모든 텍스트를 맑은 고딕(동아시아 글꼴 포함) / 12pt / #000 / 줄간격 1.3으로 통일했다. (px는 워드에 없어 본문 표준 12pt로 적용)
- 화자별 대화는 "화자 라벨(굵게) + 내용"으로 나눠 정확히 구분했고, 전체 텍스트 문단은 양쪽 정렬(justify)로 설정했다.
- PPTX도 맑은 고딕·검정으로 통일하되 슬라이드 가독성을 위해 크기는 별도 지정했다.
- 검증: 생성된 DOCX의 119개 run 전부가 글꼴/크기/색/동아시아 글꼴 기준을 만족하고 줄간격 1.3, 전체 텍스트 양쪽정렬이 적용됨을 확인했다.
- UX: 결과 미리보기 각 항목에 복사 버튼("복사"→"복사됨")과 긴 텍스트 스크롤 영역을 추가했다.
- 포트폴리오: `PORTFOLIO.md`에 개요/배경/기능/기술스택/아키텍처/트러블슈팅(3gp4 형식, Windows 인코딩, 25MB 분할, IP·CORS, job 복원)을 정리했다.

### Phase 6 — HWPX / HWP 변환 (2026-07-02)

- HWPX: 한글의 개방형 표준(OWPML, ZIP+XML)이라 외부 프로그램 없이 파이썬으로 생성 가능. `python-hwpx` 라이브러리를 도입해 `hwpx_service.build_hwpx()`를 작성했다.
- DOCX와 동일한 내용(제목/요약/결정사항/할일/담당자/화자별 대화/전체 텍스트)과 서식(맑은 고딕 / 12pt / #000 / 줄간격 130%, 전체 텍스트 양쪽정렬)을 적용했다.
- 함정: `ensure_run_style(font=...)`는 이미 등록된 글꼴만 연결한다. 맑은 고딕은 기본 fontface(함초롬돋움/바탕)에 없어 무시됐다. → header.xml의 7개 언어별 fontface 그룹에 맑은 고딕(id 2)을 직접 등록(`_register_font_face`)한 뒤 적용되도록 해결했다.
- 검증: 생성한 .hwpx를 다시 열어 `validate()` 이슈 0건, 맑은 고딕 7개 그룹 등록·12pt(height 1200)·줄간격 130%·JUSTIFY, mimetype(application/hwp+zip) STORED 첫 엔트리까지 확인했다.
- HWP(구 바이너리): 폐쇄 규격이라 한글 없이 생성 불가. `build_hwp()`는 HWPX를 만든 뒤 한컴오피스 COM 자동화(win32com)로 .hwp 저장을 시도하고, 한글/pywin32 미설치 시 명확한 안내 메시지를 반환한다.
- 다운로드 API(`/download?format=`)에 hwpx/hwp를 추가하고, 프론트에서 HWPX를 활성화(HWP는 "한글 필요" 표시)했다.

### Phase 6 — HWPX 열림 문제 해결 + HWP 변환 실제 완성 (2026-07-02)

- 증상: 처음 만든 HWPX가 한글에서 "인코딩 문제로 열 수 없음". 파일을 바이트 단위로 검증했으나 ZIP·mimetype·UTF-8·스키마·라이브러리 열기안전성 검사까지 전부 정상이었다.
- 원인 추정/해결: 유일한 비표준 처리였던 글꼴 주입을 손수 만든 XML 요소에서 **기존 글꼴 요소를 통째로 deep-copy 후 id/face만 교체**하는 방식으로 바꿨다. (구조/네임스페이스/속성 완전 보존) 이후 생성물은 한글에서 정상적으로 열림을 실제 자동화(open→True)로 확인했다.
- HWP 변환: `win32com` 직접 호출 대신 **`pyhwpx`**로 재구현했다. 한글을 백그라운드로 띄워 HWPX를 열고 `save_as(format="HWP")`로 .hwp를 저장한다.
- 보안 모듈: 한글 자동화는 파일 접근 시 보안 팝업을 띄워 자동화를 멈춘다. pyhwpx의 자동 등록이 버전 버그로 실패해, `FilePathCheckerModule.dll`(pyhwpx 번들)을 **HKCU 레지스트리에 직접 등록**하는 `_ensure_hwp_security_module()`을 추가해 변환 직전 호출한다. (별도 수동 설정 불필요)
- 의존성: `pyhwpx`, `pywin32`(Windows 전용) 추가. 한글 미설치 환경에서는 명확한 안내 메시지를 반환한다.

### Phase 6 — HWPX가 한글에서 "깨져 보이는" 진짜 원인 규명 + HWP 경로 변경 (2026-07-02)

- 증상: 다운로드한 .hwpx를 열면 `PK... mimetypeapplication/hwp+zip... version.xml...` 같은 ZIP 원본이 텍스트로 표시됨.
- 진단 과정:
  - 우리 .hwpx를 바이트 단위로 진짜 한글이 만든 파일(라이브러리 corpus)과 비교 → mimetype/STORED/엔트리 순서까지 **완전 동일**. 즉 파일 자체는 정상.
  - 한글 COM(pyhwpx)으로 우리 파일과 진짜 한글 파일을 모두 열어보니 **둘 다 raw ZIP 텍스트로 열림**.
  - 원인: 이 PC의 한글은 **HWPX(OWPML) 가져오기 필터가 없다**(pyhwpx open 지원 포맷에도 HWPX 없음, HWP/HWPML2X/OOXML만 존재). 즉 구버전 한글이라 .hwpx를 인식 못 하고 텍스트로 연다.
- 해결: HWP 변환 원본을 **HWPX → DOCX(OOXML)로 변경**. 한글은 OOXML은 폭넓게 지원하므로 `hwp.open(docx, "OOXML")` 후 `save_as(hwp, "HWP")`로 변환한다.
- 검증: 앱 경로 `build_hwp()`로 생성한 .hwp를 다시 한글로 열어 텍스트를 추출하니 **실제 문서 내용**(요약/결정사항 등)이 나옴(raw ZIP 아님). HWP 변환 정상 확인.
- UI: HWP를 활성화하고, HWPX는 "한글 2014+ 필요"로 표시(파일은 정상이나 구버전 한글은 못 엶). 안정적인 한글 문서는 HWP, 범용 문서는 DOCX 권장.

## 2026-07-03

### 코드 정리 및 문서 업데이트

- 문서 본문 구조를 `document_service.build_document_text_blocks()`로 공통화해 DOCX·HWPX가 동일한 섹션 순서를 쓰도록 정리했다.
- `documents` 라우터: 형식별 빌더를 `BUILDERS` dict로 통합, HWPX/HWP MIME 타입을 `application/hwp+zip`, `application/x-hwp`로 명시.
- `hwpx_service`: 문단 추가·서식 적용 루프 통합, 보안 모듈 레지스트리 등록을 프로세스당 1회로 캐시.
- 프론트: `READY_DOWNLOAD_FORMATS` Set으로 다운로드 가능 형식 판별 중복 제거.
- `TODO.md`: Phase 6~7 완료 반영, Phase 9(다음 단계) 우선순위 정리, 실행 명령·형식 가이드 추가.
- `PORTFOLIO.md`: HWP/HWPX 기능·트러블슈팅·향후 계획 갱신.

### README 최종 정리 (2026-07-03)

- 설치·실행(Windows/macOS), 환경변수, API 개요, SQLite 안내, HWP/HWPX 요구사항, 트러블슈팅 반영.
- 구버전 내용(PostgreSQL, Phase 0, HWP 미구현 등) 제거·현행화.

### 다음 개발 우선순위

1. 화면 캡처 (포트폴리오용)
2. 화자 분리 STT 검토 (AssemblyAI/Deepgram)

### SQLite 스키마 초안 (2026-07-03)

- DB 제품: **SQLite** (`backend/storage/jobs.db`) — 무료, 서버 불필요, MVP에 적합.
- 설계 문서: **`docs/DATABASE.md`** (DDL, ER, 생명주기, 기존 코드 매핑).
- **`jobs`:** 변환 1건. `source_type`으로 **파일 첨부(`file_upload`)** vs **앱 녹음(`browser_record`)** 구분. `recording_duration_sec`는 앱 녹음 전용.
- **`job_artifacts`:** `original_audio`, `transcript`, `dialogue`, `summary` 등 **종류(`artifact_kind`)당 job당 1행**. 재요약·재생성 시 UPDATE(덮어쓰기).
- **큰 파일:** 바이너리는 `storage/`에 두고 DB에는 경로·텍스트·JSON 메타만.
- **다운로드:** 사용자 PC 로컬 저장(Blob). **클릭마다 DB/서버에 문서를 추가하지 않음.** (선택적으로 job당 docx/hwp 등 **캐시 1개**만 유지 가능)
- 코드 연동은 아직 하지 않음 — 다음 단계에서 `job_store` → DB 레이어 교체 예정.

### SQLite 연동 구현 (2026-07-03)

- `app/db/`: SQLAlchemy `Job`, `JobArtifact` 모델 + `init_db()` / `get_db()` 세션.
- `job_store.py`: 메모리 dict 대신 SQLite CRUD. `job_to_dict()`로 기존 API 응답 형식 유지.
- `load_job_from_disk()`: 디스크에만 남은 job을 읽어 DB에 import.
- `upload` API: `source_type`, `recording_duration_sec` Form 필드 추가.
- `GET /api/jobs`, `GET /api/jobs/{id}` 라우터 추가. `main.py` lifespan에서 `init_db()` 호출.
- 프론트: 업로드 시 source_type 전달, 녹음 길이 저장, 메인 페이지에 **최근 작업** 테이블(클릭 시 상세 로드).
- 의존성: `SQLAlchemy==2.0.41` (`requirements.txt`).

### 결과 페이지 (2026-07-03)

- **`/jobs`:** 작업 이력 목록, `source_type` 필터(전체/첨부/녹음), 페이지네이션.
- **`/jobs/[jobId]`:** 작업 메타데이터, 결과 미리보기, 재요약, 문서 다운로드.
- 공통: `AppNav`, `JobsTable`, `JobResultPanel`, `src/lib/*`.
- 메인 페이지 최근 작업 → 상세 페이지로 이동, **전체 이력 보기** 링크 추가.

### 영상 → 텍스트 (2026-07-03)

- **A:** 업로드 허용 확장자에 mp4, mov, avi, mkv, webm, m4v, wmv, mpg 추가. ffmpeg `-vn`으로 음성 추출.
- **B:** `video_upload` job은 전사 전 `storage/audio/{job_id}.mp3` 추출·캐시, `job_artifacts.extracted_audio` 저장. 재전사 시 재추출 없음.
- `source_type`: `video_upload` / 작업 이력 필터 추가.

### 화면 캡처 (2026-07-03)

- `docs/screenshots/` — 메인·업로드 UI·작업 이력 캡처 저장.
- `frontend/scripts/capture-screenshots.mjs` (Playwright + 시스템 Edge).
- `backend/scripts/seed_demo_job.py` — 상세 페이지 캡처용 데모 job.
- **주의:** `jobs.db`를 IDE에서 텍스트로 열면 DB 손상 → API hang/500.

