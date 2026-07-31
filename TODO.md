# TODO

## Phase 0. 프로젝트 기획 및 기록 세팅

* [v] AI_text_transfer 프로젝트 폴더 생성
* [v] Git 초기화
* [v] docs 폴더 생성
* [v] storage 폴더 생성 (`backend/storage/`)
* [v] README.md 생성 및 작성
* [v] TODO.md 생성 및 작성
* [v] DEVELOPMENT_LOG.md 생성 및 작성
* [v] PORTFOLIO.md 생성
* [v] AGENTS.md 생성 및 작성
* [v] Cursor에서 프로젝트 폴더 열기

## Phase 1. 개발 환경 세팅

* [v] Node.js/npm 설치 확인
* [v] Next.js 프론트엔드 생성
* [v] FastAPI 백엔드 생성
* [v] 프론트엔드 실행 확인
* [v] 백엔드 실행 확인
* [v] GitHub 저장소 연결
* [v] 환경변수 파일 구성
* [v] Root .gitignore 생성

## Phase 2. 프론트엔드 기본 화면

* [v] 메인 페이지 생성
* [v] 파일 업로드 UI 생성
* [v] 요약 방식 선택 UI 생성
* [v] 변환 진행 상태 UI 생성
* [v] 결과 확인 UI 생성
* [v] 다운로드 버튼 UI 생성
* [v] 브라우저 실시간 녹음 → 파일 변환 (MediaRecorder)
* [v] 백엔드 /health 연결 테스트 영역 유지
* [v] 결과 미리보기 복사 버튼·스크롤 UX

## Phase 3. 백엔드 API

* [v] FastAPI 기본 서버 생성
* [v] health check API 생성
* [v] 파일 업로드 API 생성
* [v] 업로드 파일 저장 기능 구현
* [v] 작업 상태 관리 구조 생성

## Phase 4. 음성 텍스트 변환

* [v] Speech-to-Text API 연동
* [v] 음성 파일 텍스트 변환
* [v] 변환 결과 저장
* [v] 오디오 형식 자동 변환 (ffmpeg, 3gp/컨테이너 문제 해결)
* [v] 화자 구분 (GPT 추정, 참고용)
* [ ] 실제 화자 구분 STT 검토 (AssemblyAI/Deepgram) — 정확도 필요 시
* [v] 긴 파일 처리 (Whisper 25MB 초과 시 자동 분할·변환·합치기)

## Phase 5. AI 요약 및 정보 추출

* [v] 전체 요약 생성
* [v] 회의록 형식 요약 생성
* [v] 결정사항 추출
* [v] 할 일 추출
* [v] 담당자 추출
* [v] JSON 결과 구조 정의
* [v] 재전사 없이 요약 방식만 바꿔 다시 요약
* [v] 요약 전용 모델 분리 (`OPENAI_SUMMARY_MODEL=gpt-4o`, 전사는 mini 유지)
* [v] 요약 타입별 한국어 프롬프트·문서/전사 모드 규칙 강화 + `max_tokens`
* [v] 법률 DOCX — 고정 4부 `legal-case-report` 형식 (`legal_case_report_docx.py`)
* [v] 법률 인용 fuzzy 검증 완화 (OCR 부분 매칭)
* [v] 법률 5단계 파이프라인 (ingest→ledger→law→content→validate) — `CURSOR_프롬프트_설계서.md`
* [v] `.cursor/rules/legal-report.mdc` alwaysApply
* [v] 법률 보고서 밀도 상향 — 목표 DOCX급(4주체·불리판례·인용·절차표·density_enrich)
* [v] 육하원칙 서술 강제 — 핵심원인·쟁점·권고전략·실무코멘트 분량/형식 (`six_w.py`)
* [ ] Stage2 웹 검색 연동(판례 실시간 확인) — 현재는 검증 카탈로그만
* [ ] 긴 문서 Map-Reduce(청크) 요약 (일반 요약용; 법률 Stage1은 청크 병합 구현됨)

## Phase 6. 문서 생성

* [v] DOCX 생성 기능
* [v] PPTX 생성 기능
* [v] 문서 서식 적용 (맑은 고딕/12pt/#000/줄간격 1.3, 화자 구분, 전체 텍스트 양쪽정렬)
* [v] HWPX 생성 (python-hwpx) — 파일 규격 정상, 한글 2014+에서 열림
* [v] HWP 변환 (DOCX→한글 pyhwpx→.hwp, 보안 모듈 자동 등록) — 구버전 한글 포함 동작 확인
* [v] 문서 본문 구조 공통화 (`build_document_text_blocks`)
* [v] 연녹·회색 PPT 템플릿 (`pptx_service.py`, `theme.json`, 도형·이미지 에셋)
* [v] Job → PPT 웹 미리보기 (`/jobs/[jobId]/presentation`, `mapJobToPresentationDeck`)
* [ ] 회사/팀별 **다중** DOCX·PPTX 템플릿 선택 UI

## Phase 7. 결과 저장 및 다운로드

* [v] 결과 파일 저장 (storage/documents)
* [v] 다운로드 API 연결 (/api/jobs/{id}/download)
* [v] 다운로드 완료 사용자 피드백 (Blob 다운로드)
* [v] 서버 재시작 후 job 디스크 복원 (`load_job_from_disk`)
* [v] 작업 이력 저장 (DB) — SQLite + SQLAlchemy (`jobs`, `job_artifacts`)
* [v] SQLite + SQLAlchemy 연동 (`jobs`, `job_artifacts`)
* [v] upload API에 `source_type` (첨부 vs 앱 녹음) 반영
* [v] 결과 목록·상세 페이지 분리 (`/jobs`, `/jobs/[jobId]`)

## Phase 8. 포트폴리오 정리

* [v] 개발 배경 정리
* [v] 문제 정의 정리
* [v] 기술 스택 정리
* [v] 핵심 기능 정리
* [v] 트러블슈팅 정리
* [v] 화면 캡처 추가 (`docs/screenshots/`)
* [v] 최종 README 정리

---

## 실행 명령

### Render (웹앱)

GitHub push → Render Blueprint → [`docs/CLOUD_DEPLOY.md`](docs/CLOUD_DEPLOY.md)

### 로컬 개발

```powershell
# 백엔드 (backend 폴더)
.venv\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 프론트 (frontend 폴더)
npm run dev
```

## 문서 다운로드 형식 가이드

| 형식 | 권장 환경 | 비고 |
| --- | --- | --- |
| DOCX | 범용 | 가장 안정적, 모든 환경에서 사용 |
| PPTX | 범용 | 발표·공유용 |
| HWP | Windows + 한컴오피스 | DOCX 경유 변환, 구버전 한글 OK |
| HWPX | 한글 2014+ | 구버전 한글은 텍스트로 열림 → HWP/DOCX 사용 |

## DB (SQLite, 구현 완료)

- 상세: [`docs/DATABASE.md`](docs/DATABASE.md)
- **jobs:** 변환 1건 = 1행, `source_type`으로 첨부 vs 앱 녹음 vs 영상 구분
- **job_artifacts:** original_audio, transcript, dialogue, summary 등 **종류당 1행**
- **다운로드:** 사용자 PC 로컬 저장만 — 클릭마다 DB/서버에 중복 저장하지 않음

## Phase 9. Render 웹앱 (PC 꺼도 모바일)

* [v] `render.yaml` — Blueprint (backend + frontend)
* [v] [`docs/CLOUD_DEPLOY.md`](docs/CLOUD_DEPLOY.md)
* [v] Render CORS·`onrender.com` · API 프록시
* [v] Railway 관련 파일·문서 삭제
* [ ] GitHub push → Render Blueprint 배포 (사용자)
* [ ] 폰 LTE에서 녹음·변환 E2E (사용자)

## Phase 9b. PC 켜 둔 개발용 (ngrok)

* [v] [`docs/MOBILE_QUICKSTART.md`](docs/MOBILE_QUICKSTART.md), `scripts/start-mobile.ps1`

## Phase 10. 프로덕션 (다음)

* [v] 전사 비동기화 (`transcription_runner.py`, BackgroundTasks + 프론트 폴링)
* [v] 에러·로딩 UX — HWP/PPTX 다운로드 진행 문구, 장시간 작업 `pollJobUntil` 메시지 통일
* [ ] Render Disk (유료) 또는 DB·스토리지 개선
* [ ] 사용자 인증 (선택)

## Phase 11. 법률 시나리오 · 관제 (설계)

→ [`docs/ROADMAP_LEGAL_CONTROL.md`](docs/ROADMAP_LEGAL_CONTROL.md) — Phase A~E 단계별 로드맵

* [v] Phase A — `legal_scenario` 추측 요약 (정확성 검증·면책·문서)
* [v] Phase B — Session/Segment (30분 구간·구간 종료 업로드, `docs/reports/phase-b.md`)
* [v] Phase C — `/admin` 관제 대시보드 (`docs/reports/phase-c.md`)
* [v] Phase D — 검수·편집·발송 (`docs/reports/phase-d.md`)
* [ ] Phase E — 인증·감사·프로덕션

## Phase 12. 문서(PDF·DOCX) 읽기 · 다중 업로드

→ [`docs/reports/phase-f.md`](docs/reports/phase-f.md)

* [v] PDF·DOCX 텍스트 추출 (`document_extraction_service.py`, PyMuPDF)
* [v] 문서 다중 업로드 API (`POST /api/upload/documents`, 최대 10개)
* [v] 문서 추출 API (`POST /api/jobs/{id}/extract`)
* [v] `source_type`: `document_upload`
* [v] 메인 UI — 다중 문서 선택·추출→요약 (요약 방식 사용자 선택)
* [v] `legal_scenario` 분쟁용 프롬프트 강화 (A/B/C 시나리오·문서 상충·당사자 입장)
* [v] PDF 스캔본 OCR (Tesseract + kor 데이터)
* [v] 문서 추출 비동기 처리 (`document_extract_runner.py`, 프록시 타임아웃 대응)
* [v] DOCX 법률 시나리오 — 문장형 서술·부록 전사 제거 (`document_upload`)
* [ ] HWP/HWPX **읽기** (업로드 → 텍스트 추출)

---

## 현재 상태 요약 (2026-07-14)

**1차 MVP 핵심 기능은 완료.** 음성·영상·문서 업로드 → 전사/추출 → 요약 → DOCX/PPTX/HWP 다운로드까지 동작.

### 아직 체크 안 된 것 (TODO에 명시)

| 구분 | 항목 | 비고 |
| --- | --- | --- |
| Phase 4 | 실제 화자 구분 STT (AssemblyAI/Deepgram) | 정확도 필요할 때 |
| Phase 6 | 회사/팀별 다중 DOCX·PPTX 템플릿 | 기본 템플릿 1종은 완료 |
| Phase 9 | Render Blueprint 배포 | **사용자** 작업 |
| Phase 9 | 폰 LTE 녹음·변환 E2E | **사용자** 검증 |
| Phase 10 | Render Disk / 스토리지 개선 | 프로덕션 |
| Phase 10 | 사용자 인증 (선택) | MVP 이후 |
| Phase 11 | Phase E — 인증·감사·프로덕션 | [`ROADMAP_LEGAL_CONTROL.md`](docs/ROADMAP_LEGAL_CONTROL.md) |
| Phase 12 | HWP/HWPX 읽기 | PDF·DOCX만 지원 |

### 앞으로 할 것 (우선순위)

**지금 당장 (안정화·마무리)**

1. **인수인계** — [`HANDOVER.md`](HANDOVER.md) (로컬 폴더 전달, 회사 계정으로 신규 셋업)
2. 음성·문서 업로드 **E2E 재검증** (전사·추출 비동기 적용 후)
3. (필요 시) 회사 GitHub/Render로 **신규 배포** + LTE 테스트

**다음 기능 (우선순위 중)**

3. **긴 문서 Map-Reduce 요약** — 토큰 한도·품질
4. **법률 인용 fuzzy 검증** — OCR 오차로 항목 삭제 방지
5. **화자 구분 STT** — AssemblyAI/Deepgram PoC (필요 시)
6. **다중 템플릿** — DOCX/PPTX 테마 선택 (회사별)

**프로덕션·확장 (나중)**

7. Phase E — 관제 인증·감사 로그·프로덕션 하드닝
8. Render Disk 또는 외부 스토리지 (재시작 시 파일 유지)
9. HWP/HWPX 읽기
10. 사용자 인증·팀 권한·결제 (Out of Scope)

**완료 (2026-07-30)**

- ~~요약 모델 업그레이드~~ — `OPENAI_SUMMARY_MODEL=gpt-4o`
- ~~요약 프롬프트 강화~~ — 타입별 한국어 지시 + 문서/전사 모드

**완료 (2026-07-14)**

- ~~코드 정리~~ — 미사용 파일·함수·`generating_documents` 상태 제거
- ~~전사 비동기화~~ — `transcription_runner.py` + 프론트 폴링
- ~~UX 개선~~ — HWP/PPTX 다운로드 진행 문구, `apiDirectUrl` 통일

**Out of Scope (MVP 제외)**

- Zoom/Meet/Teams 직접 연동
- 모바일 네이티브 앱
- 실시간 화상회의 연동

---

## 다음 단계 (Phase 9 — MVP 이후, 구버전 참고)

> 아래 1~3은 완료. **「앞으로 할 것」** 섹션을 최신 우선순위로 본다.

우선순위 높음 (완료):

1. ~~**작업 이력 DB (SQLite)**~~ — 완료
2. ~~**결과 페이지**~~ — 완료
3. ~~**README 최종 정리**~~ — 완료

우선순위 중간 (→ 위 「앞으로 할 것」 4~7):

4. **화자 구분 정확도** — AssemblyAI/Deepgram
5. **문서 템플릿** — 다중 템플릿 (기본 1종 완료)
6. **에러·로딩 UX** — HWP 진행 표시 등

우선순위 낮음 / Out of Scope:

7. 사용자 인증·팀 권한
8. 결제·요금제
9. Zoom/Meet/Teams 직접 연동
10. 모바일 앱
