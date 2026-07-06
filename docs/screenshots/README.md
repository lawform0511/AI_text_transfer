# 화면 캡처 가이드

포트폴리오·README용 스크린샷은 `docs/screenshots/`에 저장합니다.

## 빠른 캡처 (Windows + Edge)

프론트(3000)와 백엔드(8000)가 실행 중일 때:

```powershell
cd frontend
powershell -ExecutionPolicy Bypass -File scripts/capture-screenshots.ps1
```

## Playwright (선택)

```powershell
cd frontend
npm install
npx playwright install chromium
npm run screenshots
```

## 캡처 전 체크

1. **백엔드** — `http://localhost:8000/health` → `healthy`
2. **작업 이력 API** — `http://localhost:8000/api/jobs` → 200 (500이면 DB 손상 가능)
3. **데모 데이터** (상세 페이지 캡처용):

```powershell
# jobs.db 탭을 닫고 백엔드를 중지한 뒤
cd backend
.venv\Scripts\python scripts\seed_demo_job.py
# 백엔드 재시작 후 캡처 스크립트 실행
```

## 파일 목록

| 파일 | 설명 |
| --- | --- |
| `01-home-full.png` | 메인 페이지 전체 |
| `02-home-upload-section.png` | 업로드·요약·진행 상태 영역 |
| `03-jobs-list.png` | 작업 이력 목록 |
| `04-job-detail-full.png` | 작업 상세 (데모 job 필요) |
| `05-job-detail-preview.png` | 결과 미리보기·다운로드 영역 |

## 주의

- **`jobs.db`를 Cursor/VS Code에서 텍스트로 열지 마세요.** 저장 시 SQLite 파일이 깨집니다.
- DB 손상 시: [`backend/scripts/seed_demo_job.py`](../backend/scripts/seed_demo_job.py) 참고.
