# AI_text_transfer 인수인계 문서

> **작성 목적:** 담당자 퇴사에 따른 프로젝트 인수인계  
> **기준일:** 2026-07-31  
> **인수 방식:** 개인 GitHub·Render 계정은 **넘기지 않음**.  
> 프로젝트 **전체 소스·문서는 PC 로컬에 있음** → 차임자가 회사 계정으로 GitHub·Render·OpenAI를 **직접 새로 셋업**하면 된다.

이 문서만 보고 **로컬 실행 → (원하면) 회사 계정으로 클라우드 재배포 → 개발 이어가기**가 가능하도록 정리했다.  
API Key 등 비밀값은 이 파일에 넣지 않는다.

---

## 0. 인수 범위 (중요)

| 넘기는 것 | 넘기지 않는 것 |
| --- | --- |
| PC에 있는 **프로젝트 폴더 전체** (`AI_text_transfer/`) | 개인 **GitHub** 계정·저장소 권한 |
| 이 문서·`README`·`docs/`·`TODO` 등 문서 | 개인 **Render** 계정·기존 배포 URL |
| 동작 원리·환경변수 **이름**·셋업 방법 | 개인 OpenAI 키를 **반드시** 이관해야 한다는 전제 (회사 키로 신규 발급 권장) |

기존에 개인 계정으로 올려 둔 GitHub/Render는 **참고용·종료 가능**하다.  
차임 후 운영·배포는 **회사 GitHub + 회사 Render + 회사 OpenAI**로 처음부터 다시 올리면 된다.

### 인수 당일 체크리스트

| # | 항목 | 확인 |
| --- | --- | --- |
| 1 | 로컬 PC에서 `AI_text_transfer` 폴더 위치·복사본 수령 (USB/공유폴더/PC 이관) | [ ] |
| 2 | 폴더 안에 `frontend/`, `backend/`, `HANDOVER.md`, `README.md` 있는지 확인 | [ ] |
| 3 | (권장) 회사 OpenAI 계정에서 API 키 **신규 발급** | [ ] |
| 4 | (배포 필요 시) 회사 GitHub·Render 계정 가입 완료 | [ ] |
| 5 | 로컬에서 backend + frontend 기동 → 스모크 테스트 통과 | [ ] |

### 로컬 스모크 테스트 (약 30분)

1. [§4 로컬 실행](#4-로컬-개발-실행)대로 백엔드·프론트 기동  
2. `http://127.0.0.1:8000/health` → healthy  
3. `http://localhost:3000` 접속  
4. 짧은 음성 파일 1개 → 변환 → 요약 → DOCX 다운로드  
5. PDF 1개(텍스트 있는 것 권장) → 추출·요약  

실패 시 → [§7 트러블슈팅](#7-장애대응--트러블슈팅)

---

## 1. 서비스 한 페이지 요약

**AI_text_transfer**는 음성·영상·문서(PDF/DOCX)를 올리면:

1. 텍스트 변환(Whisper) 또는 문서 추출/OCR  
2. GPT로 요약·결정사항·할 일·담당자(또는 법률 시나리오)  
3. DOCX / PPTX / HWPX (Windows+한글이면 HWP) 다운로드  

를 제공하는 웹 MVP다.

| 구분 | 내용 |
| --- | --- |
| 사용자 UI | Next.js (`frontend`) |
| API·AI·문서 | FastAPI (`backend`) |
| DB | SQLite `backend/storage/jobs.db` |
| 파일 | `backend/storage/` |
| 클라우드(선택) | Render — `render.yaml` Blueprint (회사 계정으로 **신규** 배포) |
| AI | OpenAI Whisper + GPT (**키 없으면 전사·요약 불가**) |

규칙: [`AGENTS.md`](AGENTS.md)  
할 일: [`TODO.md`](TODO.md)  
개발 기록: [`DEVELOPMENT_LOG.md`](DEVELOPMENT_LOG.md)

---

## 2. 차임자 셋업 순서 (회사 계정 기준)

개인 GitHub/Render를 쓰지 않으므로, 배포가 필요하면 아래 순서로 **새로** 만든다.

```
1) 로컬 폴더 수령
2) 회사 OpenAI 키 발급 → backend/.env
3) 로컬 실행·스모크 테스트
4) (선택) 회사 GitHub에 새 저장소 생성 → 코드 push
5) (선택) 회사 Render에서 Blueprint(render.yaml)로 서비스 2개 생성
6) Render에 OPENAI_API_KEY 등 env 입력 → 배포
```

### 4~5단계 요약

- GitHub: 회사 org/계정에 **빈 저장소** 만들고, 로컬 폴더를 초기 remote로 push  
  (개인 remote가 남아 있으면 `git remote -v`로 확인 후 회사 URL로 교체)  
- Render: [`docs/CLOUD_DEPLOY.md`](docs/CLOUD_DEPLOY.md) 절차를 **회사 계정**으로 진행  
  - Blueprint → `OPENAI_API_KEY` 입력  
  - frontend `NEXT_PUBLIC_API_BASE_URL` = backend의 `https://….onrender.com` **전체 URL**

기존 개인 Render URL·개인 GitHub는 인수 대상이 **아니다**. 알아둘 필요 없음.

---

## 3. 아키텍처

```
[브라우저]
    │
    ├─ 로컬: localhost:3000 ──► localhost:8000 (FastAPI)
    │
    └─ 클라우드(선택): Render frontend ──► Render backend
                              │
                    OpenAI / storage / SQLite
```

### 메인 파이프라인 (Job 1건 = 변환 1번)

| 순서 | API | 비고 |
| --- | --- | --- |
| 업로드 | `POST /api/upload` | 단일 음성·영상·녹음 |
| 문서 | `POST /api/upload/documents` | PDF·DOCX, 최대 10 |
| 혼합 | `POST /api/upload/batch` | 문서+음성≤3+영상≤2, 총≤10 |
| 텍스트화 | `POST /api/jobs/{id}/transcribe` 또는 `/extract` | 백그라운드 → 프론트 폴링 |
| 요약 | `POST /api/jobs/{id}/summarize` | `summary_type` 선택 |
| 다운로드 | `GET /api/jobs/{id}/download?format=…` | 사용자 PC에만 저장 (서버에 다운로드 이력 안 쌓음) |

### source_type

| 값 | 의미 |
| --- | --- |
| `file_upload` | 음성 첨부 |
| `video_upload` | 영상 첨부 |
| `browser_record` | 앱 녹음 |
| `document_upload` | PDF·DOCX 묶음 |
| `batch_upload` | 혼합 묶음 |

DB: [`docs/DATABASE.md`](docs/DATABASE.md)

### 부가: 세션·관제

| 경로 | 역할 |
| --- | --- |
| `/sessions`, `/sessions/record` | 세션 녹음 |
| `/admin` … | 검수·발송 |
| `/results` | 결과 |

로드맵: [`docs/ROADMAP_LEGAL_CONTROL.md`](docs/ROADMAP_LEGAL_CONTROL.md)  
인수 직후에는 **메인 업로드→요약→다운로드**만 익혀도 충분하다.

---

## 4. 로컬 개발 실행

상세 명령은 [`README.md`](README.md). 요약:

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env
# .env 에 OPENAI_API_KEY=sk-... (회사 키) 기입
.venv\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```powershell
cd frontend
npm install
# .env.local 예: NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
npm run dev
```

### 환경변수 (이름만 — 값은 직접 발급)

**backend/.env**

| 변수 | 필수 | 설명 |
| --- | --- | --- |
| `OPENAI_API_KEY` | ✅ | 회사 OpenAI 키 |
| `OPENAI_CHAT_MODEL` | ❌ | 기본 `gpt-4o-mini` (화자·OCR 등) |
| `OPENAI_SUMMARY_MODEL` | ❌ | 기본 `gpt-4o` (요약·법률) |
| `HWP_ENABLED` | ❌ | Windows+한글일 때. 클라우드 Linux는 `false` |

**frontend/.env.local**

| 변수 | 설명 |
| --- | --- |
| `NEXT_PUBLIC_API_BASE_URL` | 로컬: `http://127.0.0.1:8000` |
| `NEXT_PUBLIC_HWP_ENABLED` | 클라우드면 `false` |

> `NEXT_PUBLIC_*` 변경 시 frontend **재빌드/재배포** 필요.

> 로컬에 예전 `.env`가 남아 있을 수 있다. **개인 키가 있으면 쓰지 말고**, 회사 키로 교체한 뒤 개인 키는 폐기하는 편이 안전하다.

---

## 5. 회사 계정으로 Render 배포 (선택)

가이드: [`docs/CLOUD_DEPLOY.md`](docs/CLOUD_DEPLOY.md)

| 서비스 | Root | Runtime |
| --- | --- | --- |
| API | `backend` | Python |
| Web | `frontend` | Node 20 |

**api env:** `OPENAI_API_KEY`, `OPENAI_CHAT_MODEL=gpt-4o-mini`, `OPENAI_SUMMARY_MODEL=gpt-4o`, `HWP_ENABLED=false`  
**web env:** `NEXT_PUBLIC_API_BASE_URL` = backend `https://….onrender.com` 전체, `NEXT_PUBLIC_USE_API_PROXY=false`, `BACKEND_URL` 동일 계열

### Free 플랜 한계

| 이슈 | 비고 |
| --- | --- |
| 슬립·cold start | 15분 idle 후 첫 요청 느림 |
| 디스크 비영속 | 재배포 시 `jobs.db`·업로드 유실 가능 |
| HWP 불가 | Linux → DOCX/PPTX/HWPX |
| 스캔 PDF OCR | Tesseract 없음 → **OpenAI Vision OCR** (`openai_ocr_service.py`), 키 필요 |

`backend/Dockerfile`은 Tesseract용으로 남아 있으나, 현재 Blueprint는 **Python 런타임**이다.

---

## 6. 기능 제약 (헷갈리기 쉬운 것)

| 항목 | 내용 |
| --- | --- |
| 총 파일 | 최대 10 |
| 음성 / 영상 | 최대 3 / 2 |
| 혼합 | PDF·DOCX·음성·영상 함께 가능 (`/upload/batch`) |
| 요약 타입 | basic, meeting, decision, presentation, legal_scenario |
| 요약 모델 | `OPENAI_SUMMARY_MODEL` → 기본 gpt-4o |
| HWP | 로컬 Windows+한글만. 클라우드 불가 |
| 통화 녹음 | 앱은 마이크만. 통화파일은 **파일 업로드**가 안전 |

코드: `frontend/src/lib/media.ts`, `backend/app/services/batch_upload_config.py`

---

## 7. 장애 대응 · 트러블슈팅

| 증상 | 조치 |
| --- | --- |
| health 실패 | backend 기동·포트 8000·방화벽 |
| 프론트만 되고 API 실패 | `.env.local`의 `NEXT_PUBLIC_API_BASE_URL` |
| OpenAI 오류 | `.env` 키·따옴표·공백, 회사 키 잔액 |
| 스캔 PDF OCR 실패 | 키 확인 / 텍스트 PDF로 재시도 / 로컬 Tesseract(선택) |
| HWP 실패 (클라우드) | 정상. DOCX·HWPX 사용 |
| 요약 품질 낮음 | `OPENAI_SUMMARY_MODEL=gpt-4o`인지 확인 후 재요약 |
| 클라우드 다중 업로드 이상 | frontend URL에 `https://`·`.onrender.com` 포함 여부, 재배포 |

로컬: uvicorn / Next 콘솔, 브라우저 F12 Network.  
클라우드: Render Logs (회사 계정에 배포한 뒤).

---

## 8. 프로젝트 구조 · 자주 만지는 파일

```
AI_text_transfer/          ← PC 로컬에 전체가 있음
├── HANDOVER.md            ← 이 문서 (루트)
├── README.md
├── AGENTS.md
├── TODO.md
├── DEVELOPMENT_LOG.md
├── render.yaml
├── docs/                  # CLOUD_DEPLOY, DATABASE, ROADMAP…
├── frontend/
└── backend/
```

| 파일 | 역할 |
| --- | --- |
| `backend/app/services/transcription_service.py` | Whisper |
| `backend/app/services/summary_service.py` | 일반 요약 |
| `backend/app/services/legal_scenario_service.py` | 법률 시나리오 |
| `backend/app/services/openai_client.py` | 키·모델 (`get_summary_model`) |
| `backend/app/services/document_extraction_service.py` | PDF/DOCX |
| `backend/app/services/openai_ocr_service.py` | Vision OCR |
| `backend/app/routers/upload.py` | 업로드 API |
| `frontend/src/app/page.tsx` | 메인 UX |
| `frontend/src/lib/api.ts` | API URL·폴링 |
| `frontend/src/lib/media.ts` | 파일 개수·종류 제한 |

---

## 9. 남은 일 · Out of Scope

[`TODO.md`](TODO.md) 기준 우선순위:

1. 로컬·(신규)클라우드 E2E 검증  
2. 긴 문서 Map-Reduce 요약  
3. 법률 인용 fuzzy 검증  
4. 영구 디스크/스토리지  
5. 관제 인증 (Phase E) — [`docs/ROADMAP_LEGAL_CONTROL.md`](docs/ROADMAP_LEGAL_CONTROL.md)

**Out of Scope:** Zoom/Meet 직접 연동, 네이티브 앱, 결제·팀 권한(당분간)

---

## 10. 개발 규칙 요약

[`AGENTS.md`](AGENTS.md)

- FE: Next.js + TS + Tailwind / BE: FastAPI  
- **API 키는 프론트에 넣지 않음**  
- STT·요약·문서는 백엔드만  
- 기능 후 `TODO.md` · 중요 이력 `DEVELOPMENT_LOG.md`  

---

## 11. 보안

1. `.env` / `.env.local`은 git에 올리지 말 것 (gitignore)  
2. 인수 PC에 개인 OpenAI 키가 남아 있으면 **회사 키로 교체 후 개인 키 revoke**  
3. 클라우드에 올리면 URL이 공개될 수 있음 — **인증 없음**. 사내 시연·제한 배포 권장  
4. 업로드에 사건·개인정보가 들어갈 수 있음 → 회사 보안 정책 준수  

---

## 12. 문서 맵

| 문서 | 내용 |
| --- | --- |
| [`HANDOVER.md`](HANDOVER.md) | **인수인계 (본 문서, 루트)** |
| [`README.md`](README.md) | 설치·실행 |
| [`docs/CLOUD_DEPLOY.md`](docs/CLOUD_DEPLOY.md) | Render 배포 (회사 계정으로 신규) |
| [`docs/DATABASE.md`](docs/DATABASE.md) | SQLite |
| [`docs/MOBILE_QUICKSTART.md`](docs/MOBILE_QUICKSTART.md) | ngrok 등 |
| [`TODO.md`](TODO.md) | 할 일 |
| [`DEVELOPMENT_LOG.md`](DEVELOPMENT_LOG.md) | 변경 로그 |

---

## 13. 차임자 첫 주 제안

| 일 | 할 일 |
| --- | --- |
| Day 1 | 로컬 폴더 확인, `.env`에 회사 OpenAI 키, health + 샘플 변환 |
| Day 2 | README·이 문서·TODO 읽기, 메인 파이프라인 코드 훑기 |
| Day 3 | (필요 시) 회사 GitHub push + Render Blueprint 신규 배포 |
| Day 4 | PDF 다중·혼합 업로드, 요약 타입별 재요약 |
| Day 5 | TODO 다음 작업(품질/인증 등) 킥오프 |

---

## 14. 인계자 메모 (자유 기입)

- PC에 있는 프로젝트 경로:  
- 주 사용 목적:  
- 회사 OpenAI / 예산 담당:  
- 클라우드 배포 필요 여부:  
- 알려진 미해결 이슈:  
- 퇴사 후 Q&A 가능 기간:  

---

**끝.**  
코드는 **로컬 폴더**가 원본이다. GitHub·Render 개인 계정은 인수 대상이 아니며, 필요하면 차임자가 회사 계정으로 새로 올리면 된다.
