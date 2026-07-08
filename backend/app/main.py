from contextlib import asynccontextmanager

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

from app.db import init_db
from app.routers import upload, jobs, transcribe, summarize, documents, sessions, admin, deliveries


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="AI_text_transfer API",
    description="음성 파일을 텍스트로 변환하고 요약 및 문서 생성을 처리하는 백엔드 API",
    version="0.1.0",
    lifespan=lifespan,
)

# Next.js 프론트엔드와 통신하기 위한 CORS 설정
# localhost + 사내망 IP + HTTPS 터널 + Render 접속 허용
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=(
        r"https?://("
        r"localhost|127\.0\.0\.1|"
        r"10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+"
        r")(:\d+)?|"
        r"https://[a-zA-Z0-9-]+\.ngrok-free\.app|"
        r"https://[a-zA-Z0-9-]+\.ngrok-free\.dev|"
        r"https://[a-zA-Z0-9-]+\.ngrok\.io|"
        r"https://[a-zA-Z0-9-]+\.trycloudflare\.com|"
        r"https://[a-zA-Z0-9-]+\.devtunnels\.ms|"
        r"https://[a-zA-Z0-9-]+\.loca\.lt|"
        r"https://[a-zA-Z0-9-]+\.ts\.net|"
        r"https://[a-zA-Z0-9-]+\.onrender\.com"
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(admin.router)
app.include_router(deliveries.router)
app.include_router(sessions.router)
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