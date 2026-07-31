# Render 배포 가이드

PC·Docker·ngrok **없이** 폰(LTE)에서 **https** 로 녹음·업로드·변환하는 방법입니다.

## 구성

| Render 서비스 | Root Directory | 역할 |
| --- | --- | --- |
| `ai-text-transfer-api` | `backend` | FastAPI, Whisper, GPT, 문서 |
| `ai-text-transfer-web` | `frontend` | Next.js UI, `/api` → backend 프록시 |

브라우저는 **frontend URL만** 접속합니다.

> **HWP:** Render(Linux)에서는 **HWP 불가**. DOCX / PPTX / HWPX 사용.

---

## 사전 준비

1. [Render](https://render.com) 계정 (GitHub 연동)
2. GitHub에 이 프로젝트 **push**
3. [OpenAI API 키](https://platform.openai.com/api-keys)

---

## 1단계 — GitHub push

로컬에서 변경사항을 GitHub에 올립니다.

```powershell
cd C:\Users\PC\Desktop\Dev\AI_text_transfer
git add .
git commit -m "Render 배포 설정"
git push origin main
```

브랜치 이름이 `main`이 아니면 해당 브랜치로 push.

---

## 2단계 — Render Blueprint 배포

1. [Render Dashboard](https://dashboard.render.com) 로그인
2. **New +** → **Blueprint**
3. **Connect GitHub** → `AI_text_transfer` 저장소 선택
4. `render.yaml` 이 자동으로 읽힘 → **2개 서비스** 표시
5. **Environment Variables** 섹션에서:
   - `OPENAI_API_KEY` → `sk-...` 입력
6. **Apply** 클릭

빌드·배포에 **5~15분** 걸릴 수 있습니다.

---

## 3단계 — URL 확인

배포 완료 후:

| 서비스 | 확인 |
| --- | --- |
| **backend** (`ai-text-transfer-api`) | `https://....onrender.com/health` → `healthy` |
| **frontend** (`ai-text-transfer-web`) | `https://....onrender.com` → 메인 화면 |

**frontend URL**을 폰에 저장 — 이게 **앱 주소**입니다.

---

## 4단계 — frontend 환경변수 (중요)

**frontend** 서비스 → **Environment**:

| 변수 | 값 |
| --- | --- |
| `NEXT_PUBLIC_API_BASE_URL` | `https://ai-text-transfer-api.onrender.com` (**`.onrender.com` 포함**) |
| `NEXT_PUBLIC_USE_API_PROXY` | `false` |
| `BACKEND_URL` | backend와 동일 |

> Blueprint에서 `fromService.property: url` 은 **폐기**되었습니다.  
> 대신 `envVarKey: RENDER_EXTERNAL_URL` 로 backend 공개 URL을 받습니다.  
> 값이 비거나 짧으면 frontend Environment에서 `https://….onrender.com` **전체 URL**로 고친 뒤 재배포하세요.

> Render는 frontend·backend **둘 다 HTTPS**라 프록시 없이 backend에 **직접** 호출합니다.  
> `NEXT_PUBLIC_*` 변경 후 **반드시 재배포**(빌드)해야 브라우저에 반영됩니다.

---

## 5단계 — 폰에서 사용

1. **Wi-Fi·LTE** 상관없이 frontend **https** URL 접속
2. (첫 접속) Render Free는 **슬립에서 깨는 중** → 30~60초 걸릴 수 있음
3. **마이크 허용** → ● 녹음 또는 파일 업로드
4. **변환 시작** → DOCX / PPTX / HWPX 다운로드
5. `/jobs` 에서 이력 확인

---

## Render Free 플랜 제한

| 항목 | 내용 |
| --- | --- |
| **슬립** | 15분 미사용 시 중지 → 다음 접속 시 cold start |
| **디스크** | 영구 Volume 없음 → **재배포·재시작 시** `jobs.db`·업로드 **초기화될 수 있음** |
| **RAM** | 512MB — 긴 파일·동시 작업에 부담 |
| **타임아웃** | 긴 전사·요약은 실패할 수 있음 → 짧은 mp3부터 테스트 |
| **HWP** | Linux → 불가 |

데이터 영구 보관·상시 가동이 필요하면 Render **유료 Disk** 또는 다른 VPS 검토.

---

## 환경변수 요약

### backend

| 변수 | 필수 | 설명 |
| --- | --- | --- |
| `OPENAI_API_KEY` | ✅ | OpenAI API 키 |
| `OPENAI_CHAT_MODEL` | ❌ | 기본 `gpt-4o-mini` (화자·OCR 등) |
| `OPENAI_SUMMARY_MODEL` | ❌ | 기본 `gpt-4o` (요약·법률 시나리오) |
| `PORT` | ❌ | Render 자동 주입 |

### frontend

| 변수 | 필수 | 설명 |
| --- | --- | --- |
| `BACKEND_URL` | ✅ | backend 공개 `https://...onrender.com` |
| `NEXT_PUBLIC_USE_API_PROXY` | ✅ | `true` |
| `NODE_VERSION` | ❌ | Blueprint: `20` |

로컬 개발 env는 `backend/.env`, `frontend/.env.local` — Render와 **별개**.

---

## 트러블슈팅

### 첫 접속이 매우 느림

Render Free **슬립**에서 깨는 중. 정상. 한 번 로드 후에는 빨라짐.

### 백엔드 연결 실패 / 변환 안 됨

1. backend `/health` 직접 확인
2. frontend `BACKEND_URL`이 **https 전체 URL**인지
3. frontend **재배포** 했는지
4. Render **Logs** 탭에서 backend·frontend 오류 확인

### `OPENAI_API_KEY` 오류

backend Variables에 키가 있는지, 앞뒤 공백·따옴표 없는지 확인.

### 작업 이력이 사라짐

Free 플랜 **디스크 비영속**. 재배포마다 초기화될 수 있음.

### HWP 다운로드 실패

Linux 서버에서는 정상. **DOCX** 사용.

---

## ngrok / 로컬 (PC 켜져 있을 때만)

개발·테스트용. PC 꺼지면 접속 불가.

→ [`MOBILE_QUICKSTART.md`](MOBILE_QUICKSTART.md)

---

## 관련 파일

```
render.yaml              # Render Blueprint (루트)
docs/CLOUD_DEPLOY.md     # 이 문서
backend/.env.example
frontend/.env.example
```

## Render 대시보드에서 수동 배포 (Blueprint 없이)

Blueprint 대신 서비스 2개를 직접 만들 수도 있습니다.

**Backend:** New → Web Service → Root `backend`  
- Build: `pip install -r requirements.txt`  
- Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`  
- Plan: Free  

**Frontend:** New → Web Service → Root `frontend`  
- Build: `npm install && npm run build`  
- Start: `npm run start`  
- Env: `BACKEND_URL`, `NEXT_PUBLIC_USE_API_PROXY=true`  

Blueprint(`render.yaml`) 사용을 **권장**합니다.
