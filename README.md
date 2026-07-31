# AI_text_transfer

음성·녹음 파일을 업로드하면 AI가 텍스트로 변환하고, 요약·결정사항·할 일·담당자를 추출한 뒤 DOCX/PPTX/HWP 문서로 다운로드할 수 있는 웹 서비스입니다.

## 주요 기능

| 기능 | 설명 |
| --- | --- |
| 파일 업로드 | mp3, wav, m4a, mp4, mov, mkv 등 음성·영상 (최대 200MB) |
| 브라우저 녹음 | 앱에서 직접 녹음 후 변환 (`browser_record`) |
| Speech-to-Text | OpenAI Whisper API |
| AI 요약 | 기본 / 회의록 / 결정·할일 / 발표자료 형식 |
| 정보 추출 | 결정사항, 할 일, 담당자 (GPT) |
| 화자 구분 | GPT 추정 (참고용, 전사 후 생성) |
| 문서 다운로드 | DOCX, PPTX, HWP, HWPX |
| 작업 이력 | SQLite 저장, `/jobs` 목록·상세 페이지 |

## 기술 스택

| 영역 | 기술 |
| --- | --- |
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS |
| Backend | Python, FastAPI, SQLAlchemy |
| AI | OpenAI Whisper (`whisper-1`), GPT (`gpt-4o-mini` 기본) |
| 문서 | python-docx, python-pptx, python-hwpx, pyhwpx (HWP) |
| DB | SQLite (`backend/storage/jobs.db`) — **별도 설치 불필요** |
| 저장소 | 로컬 `backend/storage/` (uploads, transcripts, summaries, documents) |
| 오디오 변환 | imageio-ffmpeg (Whisper용 mp3 변환·분할) |

## 사전 요구사항

### 필수 (로컬 개발)

- **Node.js 20+** 및 npm
- **Python 3.11+** (3.12 권장)
- **OpenAI API 키** — [platform.openai.com](https://platform.openai.com)에서 발급

### Render 배포 (웹앱 · PC 꺼도 OK)

- [Render](https://render.com) 계정 + GitHub 저장소
- OpenAI API 키
- **무료 Free 플랜** 가능 — 상세: [`docs/CLOUD_DEPLOY.md`](docs/CLOUD_DEPLOY.md)

### 선택 (기능별)

| 기능 | 요구사항 |
| --- | --- |
| DOCX / PPTX / HWPX | Windows·Mac·Linux 모두 가능 |
| **HWP 다운로드** | **Windows + 한컴오피스(한글)** 설치 필요 |
| HWPX 열기 | 한글 **2014 이상** (구버전은 ZIP 텍스트로 보일 수 있음) |

> HWP는 DOCX를 만든 뒤 한글 COM(`pyhwpx`)으로 변환합니다. 한글이 없으면 HWP만 실패하고 DOCX/PPTX는 정상 동작합니다.

## 인수인계

담당자 변경·퇴사 시 **먼저 읽을 문서:**

→ **[`HANDOVER.md`](HANDOVER.md)** (프로젝트 루트)  
로컬 코드 인수 + 회사 계정으로 GitHub/Render/OpenAI **직접 셋업** 안내.

## 프로젝트 구조

```
AI_text_transfer/
├── HANDOVER.md        # 인수인계 (루트)
├── render.yaml        # Render Blueprint (backend + frontend)
├── frontend/          # Next.js 웹 UI
│   └── src/app/
├── backend/           # FastAPI API
│   ├── app/
│   └── storage/       # jobs.db·업로드 (Render Free: 재배포 시 초기화 가능)
├── docs/              # CLOUD_DEPLOY.md, DATABASE.md 등
├── MOBILE_USAGE.txt
├── TODO.md
└── README.md
```

## PC 꺼도 모바일

**Render**에 배포하면 PC·Docker·ngrok 없이 **https** URL로 LTE·녹음 가능.

1. GitHub push
2. Render → **New → Blueprint** → `OPENAI_API_KEY` 입력
3. frontend URL을 폰에 저장

**→ [`docs/CLOUD_DEPLOY.md`](docs/CLOUD_DEPLOY.md)**

---

## 설치 및 실행

| 방법 | PC 필요? | 문서 |
| --- | --- | --- |
| **Render (웹앱)** | ❌ | [`docs/CLOUD_DEPLOY.md`](docs/CLOUD_DEPLOY.md) |
| **모바일 (ngrok, 개발용)** | ✅ | [`docs/MOBILE_QUICKSTART.md`](docs/MOBILE_QUICKSTART.md) |
| **로컬 개발** | ✅ | 아래 [로컬 개발](#로컬-개발) |

## 로컬 개발

### 1. 저장소 클론

```bash
git clone <repository-url>
cd AI_text_transfer
```

### 2. 백엔드 설정

```powershell
cd backend

# 가상환경 생성 및 활성화 (Windows)
python -m venv .venv
.venv\Scripts\activate

# 의존성 설치 (Windows: pip.exe 차단 시 아래 명령 사용)
.venv\Scripts\python -m pip install -r requirements.txt
```

**macOS / Linux:**

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

> **중요:** 백엔드는 `backend\.venv` 가상환경으로 실행합니다.  
> 시스템 `python`에만 패키지를 설치하면 PDF 추출 등이 실패합니다. 반드시 **`.venv\Scripts\python -m pip`** 로 설치하세요.  
> Windows에서 `pip install`이 **애플리케이션 제어 정책**으로 차단되면 `pip` 대신 **`python -m pip`** 를 사용하세요.  
> `requirements.txt`는 **backend/** 폴더에 있습니다. 프로젝트 루트가 아닌 `cd backend` 후 설치하세요.  
> 새 패키지 설치 후에는 **백엔드 서버를 한 번 재시작**해야 반영됩니다.

### 3. 환경변수

`backend/.env` 파일을 만듭니다 (`.env.example` 참고):

```env
OPENAI_API_KEY=sk-...
OPENAI_CHAT_MODEL=gpt-4o-mini
```

| 변수 | 필수 | 설명 |
| --- | --- | --- |
| `OPENAI_API_KEY` | ✅ | OpenAI API 키. **프론트엔드에 넣지 마세요.** |
| `OPENAI_CHAT_MODEL` | ❌ | 요약용 GPT 모델 (기본: `gpt-4o-mini`) |

### 4. 프론트엔드 설정

```powershell
cd frontend
npm install
```

선택: `frontend/.env.local` (로컬 개발 시 API 주소 고정)

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

기본값은 `http://localhost:8000`입니다. 사내망 IP로 접속하면 프론트가 **같은 호스트의 8000 포트**로 자동 연결합니다.

### 5. 서버 실행

**터미널 1 — 백엔드** (`backend` 폴더):

```powershell
.venv\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**터미널 2 — 프론트** (`frontend` 폴더):

```powershell
npm run dev
```

브라우저: **http://localhost:3000**

- API 문서: http://localhost:8000/docs
- 헬스체크: http://localhost:8000/health

## 사용 방법

1. **변환하기** (`/`) — 파일 선택 또는 녹음 → 요약 방식 선택 → **변환 시작**
2. 결과 미리보기에서 텍스트·요약 확인 → DOCX/PPTX/HWP 다운로드
3. **작업 이력** (`/jobs`) — 이전 변환 목록 조회, 클릭 시 상세에서 재다운로드·재요약
4. **PPT 미리보기** — 작업 상세 또는 `/jobs/{id}/presentation`에서 연녹색·회색 템플릿 슬라이드 확인 후 PPTX 다운로드

### PPT 템플릿 커스터마이즈

웹 미리보기와 PPTX 다운로드는 같은 구조(Job 요약 데이터)를 사용합니다. 색상·도형·이미지는 아래 경로에서 바꿀 수 있습니다.

| 용도 | 백엔드 (PPTX 생성) | 프론트 (웹 미리보기) |
|------|-------------------|---------------------|
| 색상·도형 on/off | `backend/storage/assets/pptx/theme.json` | `frontend/src/lib/presentation-template/theme.ts` |
| 로고 | `logo.png` | `frontend/public/presentation-assets/logo.png` |
| 표지 워터마크 | `title-watermark.png` | `title-watermark.png` (동일 폴더) |
| 목차 사이드 장식 | `toc-sidebar.png` | `toc-sidebar.png` (동일 폴더) |

`theme.json` 예시:

- `colors` — 연녹·회색 팔레트 HEX
- `decorations` — `title_corner_circle`, `section_accent_bar`, `footer_bar` (true/false)
- `assets` — 위 PNG 파일명 (없으면 도형만 사용)
- `limits` — 슬라이드당 불릿 개수

데모 템플릿(샘플 데이터): http://localhost:3000/presentation-template

### 지원 업로드 형식

**음성:** `flac`, `m4a`, `mp3`, `mpeg`, `mpga`, `oga`, `ogg`, `wav`

**영상:** `mp4`, `mov`, `avi`, `mkv`, `webm`, `m4v`, `wmv`, `mpg` — ffmpeg로 **음성만 추출** 후 Whisper 전사 (`storage/audio/`에 캐시)

25MB를 넘는 추출·변환 결과는 ffmpeg로 자동 분할 후 Whisper에 전달합니다.

**문서:** `pdf`, `docx` (최대 10개) — 텍스트 레이어 추출 후, **스캔본 PDF**는 Tesseract OCR로 재시도

#### 스캔 PDF (OCR) 설정 — Windows

1. Tesseract 설치:
   ```powershell
   winget install -e --id UB-Mannheim.TesseractOCR
   ```
2. 한국어 OCR 데이터 (한 번만, **관리자 권한 불필요**):
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\install-tesseract-kor.ps1
   ```
   → `backend/storage/tessdata/` 에 `kor.traineddata` 저장
3. 백엔드 의존성 재설치 후 **서버 재시작**:
   ```powershell
   cd backend
   .venv\Scripts\python -m pip install -r requirements.txt
   .venv\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

> OCR은 페이지당 수 초 걸릴 수 있습니다. 추출 결과에는 `[p.N][OCR]` 표기가 붙습니다.

### 브라우저 녹음

- `localhost` 또는 **https** 환경에서만 동작합니다.
- IP 주소만으로 접속하면 마이크가 차단될 수 있습니다.

## 문서 다운로드 형식

| 형식 | 권장 환경 | 비고 |
| --- | --- | --- |
| **DOCX** | 범용 | 가장 안정적 |
| **PPTX** | 범용 | 발표·공유용 |
| **HWP** | Windows + 한컴오피스 | DOCX 경유 변환, 구버전 한글 OK |
| **HWPX** | 한글 2014+ | 구버전 한글은 ZIP 텍스트로 열림 → HWP/DOCX 사용 |

## API 개요

| Method | Path | 설명 |
| --- | --- | --- |
| `POST` | `/api/upload` | 파일 업로드 (`source_type`, `recording_duration_sec`) |
| `GET` | `/api/jobs` | 작업 목록 (`source_type`, `limit`, `offset`) |
| `GET` | `/api/jobs/{id}` | 작업 상세 |
| `POST` | `/api/jobs/{id}/transcribe` | Whisper 전사 |
| `POST` | `/api/jobs/{id}/summarize` | GPT 요약 (`summary_type`) |
| `GET` | `/api/jobs/{id}/download?format=` | docx / pptx / hwp / hwpx |

## 데이터베이스 (SQLite)

- 경로: `backend/storage/jobs.db`
- 서버 시작 시 `init_db()`로 테이블 자동 생성
- **SQLite CLI·별도 DB 서버 설치 불필요** (Python 내장)
- 스키마 상세: [`docs/DATABASE.md`](docs/DATABASE.md)

다운로드는 사용자 PC에 Blob으로 저장되며, **클릭할 때마다 DB에 중복 저장하지 않습니다.**

## 자주 발생하는 문제

### `pip install -r requirements.txt` 실패 (Invalid requirement)

`requirements.txt`가 UTF-16으로 저장된 경우입니다. VS Code 등에서 **UTF-8**로 다시 저장하세요.

### `cd backend` — 경로를 찾을 수 없음

이미 `backend` 폴더 안이면 `cd backend`를 다시 실행하지 마세요.

### 백엔드 연결 실패

- 백엔드를 `--host 0.0.0.0 --port 8000`으로 실행했는지 확인
- 방화벽에서 8000 포트 허용

### `database disk image is malformed`

`jobs.db`를 Cursor/VS Code에서 **텍스트 파일처럼 열었다가 저장**하면 SQLite가 깨집니다.

1. `jobs.db` 탭을 닫고 백엔드를 중지
2. `cd backend && .venv\Scripts\python scripts\seed_demo_job.py` 실행
3. 백엔드 재시작

### HWP 다운로드 실패

- Windows + 한컴오피스 설치 여부 확인
- 한글 보안 모듈·COM 자동화 허용
- 실패 시 **DOCX** 사용

### HWPX가 한글에서 깨져 보임

구버전 한글은 HWPX 필터가 없어 ZIP 원문이 텍스트로 표시됩니다. **HWP** 또는 **DOCX**를 사용하세요.

### Render에서 HWP 실패

Linux 서버에서는 HWP(COM)를 지원하지 않습니다. **DOCX / PPTX / HWPX**를 사용하세요.

### Render 배포

[`docs/CLOUD_DEPLOY.md`](docs/CLOUD_DEPLOY.md) 참고.

## 개발 문서

| 파일 | 내용 |
| --- | --- |
| [`TODO.md`](TODO.md) | 단계별 체크리스트 |
| [`DEVELOPMENT_LOG.md`](DEVELOPMENT_LOG.md) | 날짜별 개발 기록 |
| [`PORTFOLIO.md`](PORTFOLIO.md) | 포트폴리오용 정리 |
| [`docs/CLOUD_DEPLOY.md`](docs/CLOUD_DEPLOY.md) | **Render 배포 (PC 꺼도 모바일)** |
| [`docs/MOBILE_QUICKSTART.md`](docs/MOBILE_QUICKSTART.md) | PC 켜 둔 채 ngrok |
| [`docs/DATABASE.md`](docs/DATABASE.md) | SQLite 스키마 |
| [`MOBILE_USAGE.txt`](MOBILE_USAGE.txt) | 폰 녹음·LTE(ngrok) |
| [`AGENTS.md`](AGENTS.md) | Cursor AI 작업 규칙 |

## 현재 개발 단계

**MVP 완료** — 업로드·전사·요약·문서 다운로드·SQLite 작업 이력·결과 페이지까지 구현됨.

향후 검토: 화자 분리 STT(AssemblyAI 등), 회의 플랫폼 연동, 사용자 인증.

## 화면 캡처

포트폴리오용 스크린샷: [`docs/screenshots/`](docs/screenshots/)  
재캡처: `cd frontend && npm run screenshots`

프로젝트 내부용 / 포트폴리오 목적 (별도 LICENSE 파일 없음).
