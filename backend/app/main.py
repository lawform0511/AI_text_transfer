from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import upload, jobs, transcribe


app = FastAPI(
    title="AI_text_transfer API",
    description="음성 파일을 텍스트로 변환하고 요약 및 문서 생성을 처리하는 백엔드 API",
    version="0.1.0",
)

# 프론트엔드 개발 서버 주소
origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

# Next.js 프론트엔드와 통신하기 위한 CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router)
app.include_router(jobs.router)
app.include_router(transcribe.router)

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