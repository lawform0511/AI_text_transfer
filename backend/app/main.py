import os
import sys

# Windows 한글/유니코드 처리 안정화
os.environ.setdefault("PYTHONUTF8", "1")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import upload, jobs, transcribe, summarize, documents


app = FastAPI(
    title="AI_text_transfer API",
    description="음성 파일을 텍스트로 변환하고 요약 및 문서 생성을 처리하는 백엔드 API",
    version="0.1.0",
)

# Next.js 프론트엔드와 통신하기 위한 CORS 설정
# localhost + 사내망 IP(10.x, 192.168.x) 접속 허용
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router)
app.include_router(jobs.router)
app.include_router(transcribe.router)
app.include_router(summarize.router)
app.include_router(documents.router)

@app.get("/")
def read_root():
    return {
        "message": "AI_text_transfer backend is running",
        "status": "ok",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "AI_text_transfer API",
    }