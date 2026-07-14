# Tesseract 한국어 OCR 데이터(kor) — 프로젝트 로컬 폴더에 설치 (관리자 권한 불필요)
$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path $PSScriptRoot -Parent
$Tessdata = Join-Path $ProjectRoot "backend\storage\tessdata"
$KorFile = Join-Path $Tessdata "kor.traineddata"
$EngFile = Join-Path $Tessdata "eng.traineddata"
$KorUrl = "https://github.com/tesseract-ocr/tessdata_fast/raw/main/kor.traineddata"

$SystemTessdata = "C:\Program Files\Tesseract-OCR\tessdata"
$SystemEng = Join-Path $SystemTessdata "eng.traineddata"

if (-not (Test-Path $SystemTessdata)) {
    Write-Host "Tesseract가 설치되어 있지 않습니다. 먼저 실행하세요:" -ForegroundColor Red
    Write-Host "winget install -e --id UB-Mannheim.TesseractOCR"
    exit 1
}

New-Item -ItemType Directory -Force -Path $Tessdata | Out-Null

if (-not (Test-Path $EngFile)) {
    if (Test-Path $SystemEng) {
        Write-Host "eng.traineddata 복사 중..."
        Copy-Item $SystemEng $EngFile
    } else {
        Write-Host "경고: eng.traineddata를 찾지 못했습니다. OCR 품질이 떨어질 수 있습니다." -ForegroundColor Yellow
    }
}

if (Test-Path $KorFile) {
    Write-Host "이미 kor.traineddata가 있습니다: $KorFile"
} else {
    Write-Host "한국어 OCR 데이터 다운로드 중..."
    Invoke-WebRequest -Uri $KorUrl -OutFile $KorFile
    Write-Host "완료: $KorFile"
}

Write-Host ""
Write-Host "설치 위치: $Tessdata"
Get-ChildItem $Tessdata -Filter "*.traineddata" | ForEach-Object { Write-Host "  - $($_.Name)" }
Write-Host ""
Write-Host "백엔드 서버를 재시작한 뒤 PDF 변환을 다시 시도하세요." -ForegroundColor Green
