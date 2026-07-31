# AI_text_transfer — 포트폴리오

## 1. 프로젝트 개요

**AI_text_transfer**는 음성·녹음·영상·화상회의 녹화 파일을 업로드(또는 브라우저에서 직접 녹음)하면,
AI가 **텍스트로 변환**하고 **요약·결정사항·할 일·담당자**를 추출한 뒤,
**DOCX / PPTX 문서로 다운로드**할 수 있는 웹 서비스입니다.

- 한 줄 소개: "회의 녹음을 올리면 회의록 문서가 나온다."
- 개발 형태: 프론트엔드(Next.js) + 백엔드(FastAPI) 분리 구조
- 개발 기간: (진행 중)

---

## 2. 개발 배경 / 문제 정의

- 회의·상담·강의 녹음을 사람이 직접 받아쓰고 정리하는 데 시간이 많이 든다.
- 녹음 파일은 형식(m4a, 3gp, webm 등)이 제각각이고, 길이가 길면 처리도 까다롭다.
- "녹음 → 텍스트 → 핵심 정리 → 문서화"의 반복 작업을 자동화하면 실무 시간을 크게 줄일 수 있다.

이 프로젝트는 그 흐름 전체를 **버튼 몇 번**으로 끝내는 것을 목표로 했습니다.

---

## 3. 핵심 기능

| 기능 | 설명 |
| --- | --- |
| 파일 업로드 | mp3, m4a, wav, mp4, webm 등 오디오/영상 업로드 |
| 실시간 녹음 | 브라우저 마이크로 직접 녹음 후 바로 변환 (MediaRecorder) |
| 음성 → 텍스트 | OpenAI Whisper로 한국어 전사 |
| 화자 구분 | GPT로 대화를 화자별(화자 1/화자 2)로 추정 분리 |
| AI 요약 | 기본 요약 / 회의록 / 결정·할일 중심 / 발표자료 / 법률 시나리오 |
| 법률 보고서 | 5단계 파이프라인(사실원장→법령카탈로그→content→검증) 후 4부 DOCX |
| 정보 추출 | 결정사항·할 일·담당자를 JSON 구조로 추출 |
| 재요약 | 재전사 없이 요약 방식만 바꿔 다시 생성 (비용·시간 절약) |
| 문서 생성 | DOCX / PPTX / HWP / HWPX 다운로드 (맑은 고딕, 12pt, 줄간격 1.3) |

---

## 4. 기술 스택

**프론트엔드**
- Next.js (App Router), TypeScript, React
- Tailwind CSS
- 브라우저 MediaRecorder API (실시간 녹음), Fetch API (Blob 다운로드)

**백엔드**
- Python FastAPI
- OpenAI Whisper (STT) + GPT `gpt-4o-mini` (요약/추출/화자 구분)
- imageio-ffmpeg (오디오 포맷 변환·분할)
- python-docx / python-pptx (문서 생성)
- python-hwpx (HWPX 생성) / pyhwpx (HWP 변환, Windows·한글 필요)
- **SQLite** (작업 이력) — [`docs/DATABASE.md`](docs/DATABASE.md), `GET /api/jobs`, `/jobs` UI

**설계 특징**
- AI API 키는 백엔드에만 두고 프론트에 노출하지 않음
- OpenAI 호출은 표준 `urllib` 기반 클라이언트로 통일 (Windows 프록시·인코딩 문제 회피)
- 작업(job)은 SQLite + `storage/` 파일; 서버 재시작 후 `load_job_from_disk()`로 복원 가능
- **다운로드**는 Blob으로 사용자 PC에 저장 — 클릭마다 DB/서버에 문서 복제하지 않음

---

## 5. 처리 흐름 (아키텍처)

```
[브라우저]
  파일 업로드 / 마이크 녹음
        │
        ▼
POST /api/upload ─────────────► 파일 저장 + job 생성
        │
        ▼
POST /api/jobs/{id}/transcribe
        │  1) ffmpeg로 16kHz 모노 mp3 변환 (형식 문제 근본 해결)
        │  2) 24MB 초과 시 10분 단위로 자동 분할
        │  3) Whisper로 조각별 전사 후 합치기
        │  4) GPT로 화자 구분(추정)
        ▼
POST /api/jobs/{id}/summarize ─► GPT 요약 + 결정/할일/담당자 추출
        │
        ▼
GET /api/jobs/{id}/download?format=docx|pptx|hwpx|hwp ─► 문서 생성·다운로드
        │  HWP: DOCX → 한글(OOXML) → .hwp (구버전 한글 호환)
        │  HWPX: OWPML 직접 생성 (한글 2014+)
```

- 저장 위치: `storage/uploads`(원본), `storage/transcripts`(전사·화자대화), `storage/summaries`(요약 JSON), `storage/documents`(문서 캐시), `storage/jobs.db`(SQLite)

### 5-1. 데이터 저장 (SQLite)

```
[jobs]  변환 1건
  source_type: file_upload | browser_record
  status, summary_type, timestamps ...

[job_artifacts]  종류당 1행 (다운로드 클릭마다 추가 X)
  original_audio → uploads/
  transcript, dialogue → 텍스트 + transcripts/
  summary → JSON + summaries/
  document_* → (선택) job당 형식별 1개 캐시

[다운로드]  GET /download → FileResponse → 브라우저 → 사용자 PC
```

상세 스키마: [`docs/DATABASE.md`](docs/DATABASE.md)

---

## 6. 주요 트러블슈팅 (핵심 경험)

### 6-1. "Invalid file format" — 확장자만 m4a인 3gp 파일
- 증상: 업로드는 되는데 Whisper가 형식을 거부.
- 원인: 파일 매직바이트가 `ftyp3gp4`. 확장자만 `.m4a`이고 실제로는 3GPP 컨테이너였음. (공식 SDK로도 동일 실패 → 파일 문제로 특정)
- 해결: 업로드 파일을 **항상 ffmpeg로 16kHz 모노 mp3로 재인코딩**한 뒤 전송. 어떤 컨테이너가 와도 처리 가능해짐.

### 6-2. Windows 한글 인코딩 오류 (`ascii`/`latin-1` codec can't encode `\u314a`)
- 증상: 한국어 처리 시 OpenAI 호출 단계에서 인코딩 오류 반복.
- 해결: OpenAI SDK/httpx 대신 **표준 urllib 기반 클라이언트**로 전환, 시스템 프록시 우회, `PYTHONUTF8` 설정, API 키의 보이지 않는 문자(BOM 등) 정제.

### 6-3. Whisper 25MB 파일 제한 (긴 회의 녹음)
- 증상: 약 52분 이상 녹음은 변환 실패.
- 해결: 변환된 mp3가 24MB를 넘으면 ffmpeg로 **10분 단위 분할 → 조각별 전사 → 텍스트 결합**.

### 6-4. 사내망 IP 접속 시 동작 불가
- 증상: `localhost`가 아닌 IP로 접속하면 프론트가 백엔드를 못 찾고, 마이크 녹음도 차단됨.
- 해결: 프론트에서 접속 호스트 기반으로 백엔드 URL 동적 결정, 백엔드 CORS를 사설 IP 대역까지 허용. (마이크 녹음은 브라우저 보안 정책상 localhost/https 필요 — UI에 안내)

### 6-5. 다운로드 시 "작업 정보를 찾을 수 없습니다"
- 원인: job이 인메모리라 서버 재시작 시 소실.
- 해결: 메모리에 없으면 저장된 파일(전사/요약)로 **job을 복원**하는 폴백 추가. (DB 없이 견고성 확보)

### HWPX가 한글에서 "깨져 보이는" 문제
- 증상: .hwpx를 열면 `PK... mimetype...` ZIP 원본이 텍스트로 표시됨.
- 원인: 구버전 한글은 HWPX(OWPML) 가져오기 필터가 없음. 파일 자체는 진짜 한글 파일과 바이트 구조 동일.
- 해결: 실무용 한글 문서는 **HWP(DOCX 경유 변환)** 또는 **DOCX** 권장. HWPX는 한글 2014+ 환경용.

---

## 7. 화면 캡처

| 화면 | 파일 |
| --- | --- |
| 메인 (변환하기) | ![메인 화면](docs/screenshots/01-home-full.png) |
| 업로드·요약·진행 UI | ![업로드 영역](docs/screenshots/02-home-upload-section.png) |
| 작업 이력 목록 | ![작업 이력](docs/screenshots/03-jobs-list.png) |

캡처 재생성: [`docs/screenshots/README.md`](docs/screenshots/README.md)  
데모 job 시드: `backend/scripts/seed_demo_job.py` → 상세 페이지(`04-job-detail-*.png`) 추가 캡처 가능

---

## 8. 성과 / 배운 점

- 외부 AI API를 실제 서비스 흐름(업로드→변환→요약→문서화)에 통합하는 전 과정을 경험.
- 실행 환경(Windows)에서만 발생하는 인코딩·프록시·파일 형식 문제를 **매직바이트 분석, 계층별 격리 테스트**로 원인 규명.
- "동작하게" 만드는 것을 넘어 **실사용 시 터질 문제(긴 파일, 재시작, 형식 다양성)**를 선제적으로 방어.

---

## 9. 향후 계획

- 실제 음성 기반 화자 구분(AssemblyAI/Deepgram) 도입 검토
- 문서 템플릿 다양화 (팀/회사별 서식)
- HWP 변환 UX (진행 표시, 한글 미설치 안내)
- 작업 상세 화면 캡처 (데모 job 시드 후)
