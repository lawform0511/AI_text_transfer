# 모바일에서 사용하기

## PC 꺼도 써야 한다 → **클라우드 배포 (필수)**

| | PC 켜야 함? | 비용 |
|--|-------------|------|
| ngrok + 로컬 | ✅ **켜야 함** | 무료 |
| **Render** | ❌ | **무료** (슬립·데이터 유실 주의) |

**→ [`docs/CLOUD_DEPLOY.md`](CLOUD_DEPLOY.md)** (Render Blueprint `render.yaml`)

---

## PC 켜 둔 채로만 (개발·테스트)

**결제 없이** PC에서 서버 + ngrok:

상세·다른 터널: [`MOBILE_USAGE.txt`](../MOBILE_USAGE.txt)

---

## 1. 최초 1회

### OpenAI 키

`backend/.env`:

```env
OPENAI_API_KEY=sk-...
OPENAI_CHAT_MODEL=gpt-4o-mini
```

### ngrok (HTTPS 터널)

1. https://ngrok.com 가입 (무무)
2. PowerShell:

```powershell
winget install ngrok.ngrok
ngrok config add-authtoken 여기에_토큰
```

### Python·Node (아직 없으면)

- 백엔드: `backend`에서 `.venv` + `pip install -r requirements.txt`
- 프론트: `frontend`에서 `npm install`

---

## 2. 매번 사용 (3단계)

### 방법 A — 스크립트 (Windows)

프로젝트 **루트** PowerShell:

```powershell
.\scripts\start-mobile.ps1
```

백엔드·프론트 창이 열리면, **새 터미널**에서:

```powershell
ngrok http 3000
```

### 방법 B — 터미널 3개 직접

**터미널 1 — 백엔드**

```powershell
cd backend
.venv\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**터미널 2 — 프론트**

```powershell
cd frontend
npm run dev
```

**터미널 3 — ngrok**

```powershell
ngrok http 3000
```

출력 예:

```text
Forwarding   https://abc123.ngrok-free.app -> http://localhost:3000
```

---

## 3. 폰에서

1. **https://abc123.ngrok-free.app** 접속 (Wi-Fi·LTE 둘 다 OK)
2. ngrok 경고 → **Visit Site**
3. **마이크 허용**
4. ● **녹음 시작** 또는 파일 업로드 → **변환 시작**
5. DOCX / PPTX 다운로드

---

## 확인

| 체크 | 방법 |
| --- | --- |
| PC 백엔드 | http://localhost:8000/health → `healthy` |
| PC 프론트 | http://localhost:3000 |
| ngrok 경유 | https://[ngrok주소]/health → `healthy` |
| 녹음 버튼 | ngrok **https** 로 접속했을 때만 활성 |

---

## 자주 맞는 문제

**「백엔드 API 주소를 찾을 수 없습니다」**

- ngrok 주소가 **https** 인지 확인
- PC에서 터미널 1·2가 살아 있는지 확인
- ngrok은 **3000**만 터널 (8000 아님)

**녹음 버튼 회색**

- `http://192.168…` 로 접속 중 → ngrok **https** 로 다시 접속

**ngrok 명령 없음**

- `winget install ngrok.ngrok` 후 터미널 재시작

**PC 끄면 접속 안 됨**

- 정상. ngrok은 PC가 켜져 있을 때만 동작 (무료·로컬 방식)

---

## 다음 (나중에)

- URL 고정·PC 없이: [`CLOUD_DEPLOY.md`](CLOUD_DEPLOY.md) (Render)
- HWP: **로컬 Windows + 한컴** 에서만
