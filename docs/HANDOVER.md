# AI_text_transfer 인수인계 문서

> **작성 목적:** 담당자 퇴사에 따른 개발·운영 인수인계  
> **기준일:** 2026-07-31  
> **배포 브랜치:** `main` (GitHub: `https://github.com/phj918189/AI_text_transfer`)  
> **개발 브랜치(과거):** `Willy` — 최신 작업은 `main`에 merge 완료. **배포·작업은 `main`만 보면 됨.**

이 문서만 읽고도 **로컬 실행 → Render 확인 → 장애 대응 → 다음 개발**까지 이어갈 수 있게 정리했다.  
상세 설치·DB·배포는 기존 문서를 링크한다. **비밀키(API Key)는 이 문서에 넣지 않는다.** 오프라인으로 전달할 것.

---

## 0. 인수인계 당일 체크리스트 (인수자 + 인계자)

### 계정·권한 (반드시 오프라인으로 넘길 것)

| # | 항목 | 인계 방법 | 확인 |
| --- | --- | --- | --- |
| 1 | GitHub 저장소 접근 (`phj918189/AI_text_transfer` 또는 이관된 org) | Collaborator / Transfer 이전 | [ ] |
| 2 | **OpenAI API Key** (`sk-…`) | 비밀번호 관리자 / 별도 안전한 채널 | [ ] |
| 3 | OpenAI 결제·사용량 대시보드 접근 | 계정 이관 또는 회사 계정으로 키 재발급 | [ ] |
| 4 | **Render** 계정·워크스페이스 (서비스 2개) | 멤버 초대 또는 소유권 이전 | [ ] |
| 5 | Render에 등록된 `OPENAI_API_KEY`가 새 키로 갱신됐는지 | backend Environment | [ ] |
| 6 | 프론트·백엔드 **실제 URL** (onrender.com) | 아래에 기입 | [ ] |
| 7 | 로컬 `backend/.env`, `frontend/.env.local` 복사본 | PC 인수 시 또는 재생성 안내 | [ ] |

**배포 URL (인수자가 기입):**

| 서비스 | URL |
| --- | --- |
| Frontend (사용자 접속) | `https://________________.onrender.com` |
| Backend API | `https://________________.onrender.com` |
| Backend health | 위 URL + `/health` → `{"status":"healthy",...}` |

### 인수 후 1시간 스모크 테스트

1. Frontend 접속 → 메인 화면 로드  
2. Backend `/health` 직접 호출  
3. 짧은 mp3 1개 업로드 → 변환 시작 → 요약 완료 → DOCX 다운로드  
4. PDF(가능하면 텍스트 레이어 있는 것) 1~2개 업로드 → 추출·요약  
5. `/jobs` 목록에 이력 표시  
6. (선택) `/admin` 관제 화면 진입  

실패 시 → [§7 트러블슈팅](#7-장애대응--트러블슈팅)

---

## 1. 서비스가 뭔지 (한 페이지 요약)

**AI_text_transfer**는 음성·영상·문서(PDF/DOCX)를 올리면:

1. 텍스트로 변환(Whisper) 또는 문서 추출/OCR  
2. GPT로 요약·결정사항·할 일·담당자(또는 법률 시나리오) 생성  
3. DOCX / PPTX / HWPX (로컬 Windows면 HWP) 다운로드  

을 제공하는 **웹 MVP**다.

| 구분 | 내용 |
| --- | --- |
| 사용자 UI | Next.js (`frontend`) |
| API·AI·문서 | FastAPI (`backend`) |
| DB | SQLite `backend/storage/jobs.db` |
| 파일 | `backend/storage/` (uploads, transcripts, summaries, documents, audio, tessdata) |
| 클라우드 | Render Free 2서비스 (`render.yaml`) |
| AI 비용 | OpenAI (Whisper + GPT). **키가 없으면 전사·요약 전부 실패** |

프로젝트 규칙·범위: [`AGENTS.md`](../AGENTS.md)  
할 일: [`TODO.md`](../TODO.md)  
개발 기록: [`DEVELOPMENT_LOG.md`](../DEVELOPMENT_LOG.md)

---

## 2. 아키텍처

```
[브라우저] ──HTTPS──► [Render: frontend Next.js]
                              │
                              │ NEXT_PUBLIC_API_BASE_URL
                              │ (backend 직접 호출, proxy=false)
                              ▼
                       [Render: backend FastAPI]
                              │
                    ┌─────────┼─────────┐
                    ▼         ▼         ▼
               OpenAI     storage/   SQLite
              Whisper/GPT  파일들    jobs.db
```

### 메인 변환 파이프라인 (Job 1건 = 변환 1번)

| 순서 | API / 동작 | 비고 |
| --- | --- | --- |
| 1 업로드 | `POST /api/upload` (단일 음성·영상·녹음) | `source_type`: file_upload / browser_record / video_upload |
| 1' 문서 | `POST /api/upload/documents` | PDF·DOCX만, 최대 10 |
| 1'' 혼합 | `POST /api/upload/batch` | PDF/DOCX + 음성≤3 + 영상≤2, 총≤10 |
| 2 텍스트화 | `POST /api/jobs/{id}/transcribe` 또는 `/extract` | **BackgroundTasks** → 프론트 **폴링** |
| 3 요약 | `POST /api/jobs/{id}/summarize` | body: `{ "summary_type": "basic\|meeting\|decision\|presentation\|legal_scenario" }` |
| 4 다운로드 | `GET /api/jobs/{id}/download?format=docx\|pptx\|hwp\|hwpx` | **서버에 다운로드 이력 중복 저장 안 함** (로컬 Blob) |

### source_type 값

| 값 | 의미 |
| --- | --- |
| `file_upload` | 음성 파일 첨부 |
| `video_upload` | 영상 첨부 (ffmpeg로 음성 추출 후 Whisper) |
| `browser_record` | 앱 내 MediaRecorder 녹음 |
| `document_upload` | PDF·DOCX 묶음 |
| `batch_upload` | 문서+음성+영상 혼합 묶음 |

DB 설계: [`docs/DATABASE.md`](DATABASE.md)

### 부가 기능 (관제·세션)

법률/현장용 **세션 녹음 → 구간 → 관리자 검수·발송** 흐름이 있다.

| 경로 | 역할 |
| --- | --- |
| `/sessions`, `/sessions/record` | 사용자 세션·녹음 |
| `/admin`, `/admin/sessions/...`, `/admin/segments/...` | 관제·승인·발송 |
| `/results` | 발송 결과 쪽 UI |

설계·로드맵: [`docs/ROADMAP_LEGAL_CONTROL.md`](ROADMAP_LEGAL_CONTROL.md), `docs/reports/phase-*.md`

> 관제/세션은 MVP 코어(업로드→요약→다운로드)와 **별 트랙**이다. 인수 직후 우선순위가 메인 업로드면 먼저 메인만 익혀도 된다.

---

## 3. 저장소·브랜치·디렉터리

### Git

- **배포·기준 브랜치:** `main`  
- 과거 작업 브랜치 `Willy`는 `main`에 merge됨. 새 작업은 `main`에서 feature 브랜치 권장.  
- Remote: `https://github.com/phj918189/AI_text_transfer.git`  
  (회사 계정으로 fork/이전 시 remote URL만 바꾸면 됨)

### 주요 경로

```
AI_text_transfer/
├── render.yaml                 # Render Blueprint
├── AGENTS.md                   # 개발 규칙·범위
├── README.md                   # 설치·실행 진입점
├── TODO.md                     # 할 일
├── DEVELOPMENT_LOG.md          # 변경 이력
├── docs/
│   ├── HANDOVER.md             # ← 이 문서
│   ├── CLOUD_DEPLOY.md         # Render 배포
│   ├── DATABASE.md             # SQLite 설계
│   ├── MOBILE_QUICKSTART.md    # ngrok 등 로컬 모바일
│   └── ROADMAP_LEGAL_CONTROL.md
├── frontend/                   # Next.js
│   └── src/
│       ├── app/                # 페이지 (page = RSC/클라이언트)
│       ├── components/         # UI
│       ├── lib/                # api.ts, media.ts, constants…
│       └── views/              # page 묶음 뷰
└── backend/
    ├── app/
    │   ├── main.py             # FastAPI 엔트리
    │   ├── routers/            # upload, jobs, transcribe, extract, summarize, documents, sessions, admin…
    │   ├── services/           # Whisper, 요약, OCR, DOCX/PPTX, legal…
    │   └── db/                 # SQLAlchemy
    ├── storage/                # ※ gitignore 다수. 런타임 생성
    ├── Dockerfile              # Tesseract용 (현재 Render는 Python 런타임 사용)
    ├── requirements.txt
    └── .env.example
```

### 백엔드 서비스 파일 (자주 건드리는 곳)

| 파일 | 역할 |
| --- | --- |
| `services/transcription_service.py` | Whisper STT |
| `services/transcription_runner.py` | 전사 백그라운드 |
| `services/summary_service.py` | 일반 요약 프롬프트·호출 |
| `services/legal_scenario_service.py` | 법률 시나리오 |
| `services/openai_client.py` | API 키·**모델 선택** (`get_chat_model` / `get_summary_model`) |
| `services/document_extraction_service.py` | PDF/DOCX 추출, Tesseract |
| `services/openai_ocr_service.py` | 스캔 PDF Vision OCR (Render용) |
| `services/batch_extraction_service.py` | 혼합 업로드 텍스트화 |
| `services/document_service.py` | DOCX 등 |
| `services/pptx_service.py` | PPTX |
| `services/job_store.py` | Job CRUD·artifact |
| `routers/upload.py` | `/upload`, `/upload/documents`, `/upload/batch` |

### 프론트 핵심

| 파일 | 역할 |
| --- | --- |
| `src/app/page.tsx` | 메인 업로드·변환 UX |
| `src/lib/api.ts` | API URL, 폴링, JSON 에러 처리 |
| `src/lib/backend-url.ts` | Render URL `https://` 보정 |
| `src/lib/media.ts` | 확장자·개수 제한(총10/음성3/영상2) |
| `src/lib/constants.ts` | 요약 타입·다운로드 옵션 |

---

## 4. 로컬 개발 실행

상세 명령은 [`README.md`](../README.md) 「로컬 개발」 절을 따른다. 요약만:

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env   # 후 OPENAI_API_KEY 등 기입
.venv\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

`http://127.0.0.1:8000/health` 확인.

### Frontend

```powershell
cd frontend
npm install
# .env.local 예: NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
npm run dev
```

`http://localhost:3000`

### 환경변수 (로컬)

**backend/.env**

| 변수 | 필수 | 설명 |
| --- | --- | --- |
| `OPENAI_API_KEY` | ✅ | OpenAI 키 |
| `OPENAI_CHAT_MODEL` | ❌ | 기본 `gpt-4o-mini` (화자 분리·OCR 등) |
| `OPENAI_SUMMARY_MODEL` | ❌ | 기본 `gpt-4o` (요약·법률 시나리오) |
| `HWP_ENABLED` | ❌ | Windows+한글일 때 HWP. Render는 `false` |
| `SEGMENT_SLICE_MINUTES` | ❌ | 세션 구간 길이(분) |

**frontend/.env.local**

| 변수 | 필수 | 설명 |
| --- | --- | --- |
| `NEXT_PUBLIC_API_BASE_URL` | 로컬 ✅ | 예: `http://127.0.0.1:8000` |
| `NEXT_PUBLIC_USE_API_PROXY` | ❌ | 로컬은 보통 직접 URL |
| `NEXT_PUBLIC_HWP_ENABLED` | ❌ | Render에서는 `false` |

> `NEXT_PUBLIC_*` 는 **빌드 시** 박힌다. 값 바꾸면 frontend **재빌드/재배포** 필수.

---

## 5. Render 운영

상세: [`docs/CLOUD_DEPLOY.md`](CLOUD_DEPLOY.md)

### 서비스 구성 (`render.yaml`)

| 서비스명 | Root | Runtime | 역할 |
| --- | --- | --- | --- |
| `ai-text-transfer-api` | `backend` | **Python** | FastAPI |
| `ai-text-transfer-web` | `frontend` | Node 20 | Next.js |

> 한때 Docker+Tesseract로 바꾸려다 Blueprint/기존 서비스 이슈로 **Python 런타임으로 복구**했다.  
> 스캔 PDF는 Render에서 **OpenAI Vision OCR** (`openai_ocr_service.py`)을 쓴다. `OPENAI_API_KEY` 필수.

### 배포 방법

1. `git push origin main`  
2. Render가 `main` auto-deploy면 자동 빌드  
3. 안 되면 Dashboard → 각 서비스 → **Manual Deploy → Deploy latest commit**  
4. frontend env(`NEXT_PUBLIC_*`) 바꿨으면 **반드시 frontend 재배포**

### Render env (운영 확인용)

**api**

- `OPENAI_API_KEY` (필수, Dashboard에서 sync:false로 입력)
- `OPENAI_CHAT_MODEL=gpt-4o-mini`
- `OPENAI_SUMMARY_MODEL=gpt-4o`
- `HWP_ENABLED=false`

**web**

- `NEXT_PUBLIC_API_BASE_URL` = backend **전체** `https://….onrender.com` (짧은 호스트명만 있으면 직접 수정)
- `NEXT_PUBLIC_USE_API_PROXY=false`
- `NEXT_PUBLIC_HWP_ENABLED=false`
- `BACKEND_URL` = backend URL과 동일 계열

### Free 플랜 한계 (인수자에게 미리 알릴 것)

| 이슈 | 대응 |
| --- | --- |
| 15분 idle → 슬립, 첫 요청 느림 | 정상. 유료로 상시 기동 가능 |
| 디스크 **비영속** | 재배포 시 `jobs.db`·업로드 유실 가능 → 중요 데이터는 로컬/백업 |
| RAM 512MB | 긴 영상·다수 PDF는 실패·타임아웃 가능 |
| HWP 불가 | Linux. DOCX/PPTX/HWPX 사용 |
| OpenAI 비용 | 요약은 gpt-4o라 mini보다 비쌈. 비용 압박 시 `OPENAI_SUMMARY_MODEL=gpt-4o-mini` |

---

## 6. 기능별 동작·제약 (인수자가 헷갈리기 쉬운 것)

### 업로드 개수

| 종류 | 제한 |
| --- | --- |
| 총 파일 | 최대 **10** |
| 음성 | 최대 **3** |
| 영상 | 최대 **2** |
| PDF/DOCX | 총 10 안에서 |
| 혼합 | 문서+음성+영상 OK (`/api/upload/batch`) |
| 단일 음성·영상 1개 | 기존 `/api/upload` |

코드: `frontend/src/lib/media.ts`, `backend/app/services/batch_upload_config.py`

### 요약 타입

| 값 | 용도 |
| --- | --- |
| `basic` | 일반 요약 |
| `meeting` | 회의록형 |
| `decision` | 결정·할일 중심 |
| `presentation` | 발표/슬라이드형 |
| `legal_scenario` | 분쟁·법률 시나리오 초안 (면책 문구 포함) |

- 요약 모델: `OPENAI_SUMMARY_MODEL` (기본 **gpt-4o**)  
- 프롬프트: `summary_service.py`, `legal_scenario_service.py`  
- 메인 UI 기본 선택은 `basic` — 문서 올릴 때도 사용자가 타입을 바꿔야 함.

### HWP

- **로컬 Windows + 한글:** HWP 가능 (`pyhwpx`)  
- **Render:** HWP 비활성. HWPX/DOCX/PPTX  
- 프론트: `NEXT_PUBLIC_HWP_ENABLED`

### 스캔 PDF OCR

1. 텍스트 레이어 있으면 PyMuPDF로 추출  
2. 없으면 Tesseract (로컬 Windows에 설치 시)  
3. 없으면 **OpenAI Vision OCR** (Render 경로)  
4. 실패 시 사용자에게 설치/키 안내 메시지

### 세션 녹음

- 앱 녹음은 **마이크만** 잡음. 통화 녹음(상대방 음성)은 OS 한계로 불안정.  
- 실무: 폰 통화녹음 파일 업로드가 안전.

---

## 7. 장애 대응 · 트러블슈팅

| 증상 | 원인 후보 | 조치 |
| --- | --- | --- |
| Frontend 로드만 되고 변환 실패 | Backend 슬립 / URL 잘못됨 | api `/health` 확인, `NEXT_PUBLIC_API_BASE_URL`이 `https://…onrender.com`인지, frontend 재배포 |
| 다중 PDF 업로드만 실패 | 예전엔 URL에 `https://` 누락 | `backend-url.ts` 정규화 + 직접 업로드. 최신 `main`인지 확인 |
| 스캔 PDF 「Tesseract 설치」 | Render에 Tesseract 없음 | Vision OCR은 키 필요. `OPENAI_API_KEY`·최신 코드(`openai_ocr_service`) 배포 여부 |
| 요약이 빈약함 | 예전 mini + 얇은 프롬프트 | `OPENAI_SUMMARY_MODEL=gpt-4o` + 재배포. 재요약으로 확인 |
| HWP 실패 (클라우드) | Linux | 정상. DOCX/HWPX 안내 |
| 작업 이력 사라짐 | Free 디스크 휘발 | 정상 제한. Disk 유료 또는 외부 스토리지 검토 |
| 전사·요약 타임아웃 | Free + 긴 파일 | 짧은 파일로 테스트, 로그 확인 |
| `OPENAI_API_KEY` 오류 | 키 누락·따옴표·공백 | backend env 재입력 후 재배포 |
| CORS | 프론트 도메인이 허용 목록 밖 | `backend/app/main.py` CORS regex (`onrender.com` 등) |

로그: Render → 해당 서비스 → **Logs**  
로컬: 터미널 uvicorn / Next 콘솔, 브라우저 F12 Network.

---

## 8. 현재 상태 · 남은 일

### 완료된 것 (MVP+)

- 음성·영상·문서·혼합 업로드  
- Whisper 전사 + 문서 추출 + (클라우드) Vision OCR  
- 요약 5종 + 결정/할일/담당자  
- DOCX / PPTX / HWPX (+ 로컬 HWP)  
- Job 이력 `/jobs`  
- 세션·관제(admin) 골격  
- Render Blueprint  
- 요약 모델 gpt-4o 분리·프롬프트 강화 (2026-07-30)

### 인수 직후 권장 우선순위

[`TODO.md`](../TODO.md) 「앞으로 할 것」과 동일:

1. **E2E 재검증** (업로드→요약→다운로드, Render+로컬)  
2. Render 환경변수·URL·자동배포가 `main`을 보는지 확인  
3. (품질) 긴 문서 **Map-Reduce** 요약  
4. (품질) 법률 시나리오 **인용 fuzzy 검증**  
5. (인프라) Free 디스크 → Render Disk / S3 등  
6. (보안) 관제 **인증** — Phase E [`ROADMAP_LEGAL_CONTROL.md`](ROADMAP_LEGAL_CONTROL.md)

### Out of Scope (당분간 안 함)

- Zoom/Meet/Teams 실시간 연동  
- 네이티브 모바일 앱  
- 결제·팀 권한 (제품화 시)

---

## 9. 개발 규칙 (에이전트·사람 공통)

[`AGENTS.md`](../AGENTS.md) 요약:

- FE: Next.js + TS + Tailwind / BE: FastAPI  
- **API 키는 프론트에 넣지 않음**  
- STT·요약·문서 생성은 **백엔드만**  
- 기능 후 `TODO.md` · 중요 이력은 `DEVELOPMENT_LOG.md`  
- Job 산출물은 artifact 종류당 1행, 다운로드는 로컬만  

프론트 디렉터리 관례 (프로젝트 규칙):

- `page` = 라우트  
- `views/` = page 묶음  
- page 전용 UI = `components/ui/{viewName}/` 또는 기존 `components/`  
- 공통 = Common/공통 컴포넌트 위치 따름  

---

## 10. 비용·보안 주의

1. **OpenAI 키 유출 금지** — `.env`는 gitignore. GitHub에 커밋하지 말 것.  
2. 퇴사 시 **개인 OpenAI 키를 쓰 중이었다면** 회사 키로 교체하고 개인 키는 **폐기(revoke)**.  
3. Render Free URL은 공개 인터넷에 노출된다. **인증 없음** → 사내 시연용으로만 쓰거나, Phase E 인증을 우선 검토.  
4. `gpt-4o` 요약은 토큰 비용이 큼. 예산 모니터링 권장.  
5. 업로드 파일에 개인정보·사건 자료가 들어갈 수 있음 → 회사 보안 정책에 맞게 보관·삭제.

---

## 11. 문서 맵 (어디에 뭐가 있는지)

| 문서 | 내용 |
| --- | --- |
| [`README.md`](../README.md) | 설치·실행·기능 개요 |
| [`docs/HANDOVER.md`](HANDOVER.md) | **인수인계 (본 문서)** |
| [`docs/CLOUD_DEPLOY.md`](CLOUD_DEPLOY.md) | Render 배포 절차 |
| [`docs/DATABASE.md`](DATABASE.md) | SQLite·Job 설계 |
| [`docs/MOBILE_QUICKSTART.md`](MOBILE_QUICKSTART.md) | ngrok 모바일 개발 |
| [`docs/ROADMAP_LEGAL_CONTROL.md`](ROADMAP_LEGAL_CONTROL.md) | 관제·법률 로드맵 |
| [`docs/reports/phase-*.md`](reports/) | Phase별 구현 리포트 |
| [`TODO.md`](../TODO.md) | 체크리스트·우선순위 |
| [`DEVELOPMENT_LOG.md`](../DEVELOPMENT_LOG.md) | 날짜별 변경 로그 |
| [`AGENTS.md`](../AGENTS.md) | AI/개발 규칙 |
| [`PORTFOLIO.md`](../PORTFOLIO.md) | 포트폴리오용 정리 |
| [`MOBILE_USAGE.txt`](../MOBILE_USAGE.txt) | 모바일 사용 메모 |

---

## 12. 인수자용 「첫 주」 플랜 (제안)

| 일 | 할 일 |
| --- | --- |
| Day 1 | 계정 수령, clone, 로컬 backend/frontend 기동, health·샘플 mp3 1건 |
| Day 2 | Render URL·env·Logs 숙지, 배포 한 번 Manual Deploy 연습 |
| Day 3 | PDF 다중·혼합 업로드, 요약 타입별 재요약, DOCX/PPTX 확인 |
| Day 4 | `/admin`·세션 흐름 훑기 (필요 시 ROADMAP 읽기) |
| Day 5 | TODO 중 1건(예: Map-Reduce 또는 인증) 킥오프 여부 결정 |

---

## 13. 인계자 메모 (자유 기입)

> 인수 미팅에서 채울 칸.

- 현재 주 사용 목적:  
- 주요 사용자/팀:  
- OpenAI 월 예산 한도:  
- Render 플랜 (Free / 유료):  
- 알려진 미해결 이슈:  
- 연락 가능 기간 (퇴사 후 Q&A):  

---

**끝.** 이 문서와 `README` + `CLOUD_DEPLOY` + `TODO` 세 개면 운영·개발 인수에 충분하다.  
코드 세부는 `backend/app/services/` 와 `frontend/src/app/page.tsx`부터 보면 된다.
