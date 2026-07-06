# 모바일(LTE·녹음)용 — PC에서 백엔드 + 프론트 실행
# 사용: 프로젝트 루트에서  .\scripts\start-mobile.ps1
# 그 다음 새 터미널: ngrok http 3000

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"

if (-not (Test-Path (Join-Path $Backend ".venv\Scripts\python.exe"))) {
    Write-Host "[오류] backend\.venv 가 없습니다." -ForegroundColor Red
    Write-Host "  cd backend"
    Write-Host "  python -m venv .venv"
    Write-Host "  .venv\Scripts\pip install -r requirements.txt"
    exit 1
}

if (-not (Test-Path (Join-Path $Backend ".env"))) {
    Write-Host "[경고] backend\.env 가 없습니다. OPENAI_API_KEY 를 넣으세요." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=== AI_text_transfer 모바일 모드 ===" -ForegroundColor Cyan
Write-Host "1) 백엔드·프론트 창을 엽니다."
Write-Host "2) 새 터미널에서:  ngrok http 3000"
Write-Host "3) ngrok https 주소를 폰 브라우저에 입력"
Write-Host "   가이드: docs\MOBILE_QUICKSTART.md"
Write-Host ""

Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$Backend'; Write-Host '[백엔드 :8000]' -ForegroundColor Green; .venv\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
)

Start-Sleep -Seconds 2

Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$Frontend'; Write-Host '[프론트 :3000]' -ForegroundColor Green; npm run dev"
)

Write-Host "백엔드·프론트 창을 확인한 뒤 ngrok 을 실행하세요." -ForegroundColor Green
