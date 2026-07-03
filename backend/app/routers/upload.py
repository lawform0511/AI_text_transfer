from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, UploadFile, HTTPException

from app.services.job_store import create_job
from app.services.transcription_service import SUPPORTED_AUDIO_FORMATS

router = APIRouter(prefix="/api", tags=["upload"])

# backend/app/routers/upload.py 기준으로 backend 폴더 경로
BASE_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BASE_DIR / "storage" / "uploads"

# 허용 형식은 OpenAI Whisper 지원 형식과 동일하게 유지한다.
ALLOWED_EXTENSIONS = set(SUPPORTED_AUDIO_FORMATS.keys())
SUPPORTED_LABEL = ", ".join(sorted(fmt.lstrip(".") for fmt in ALLOWED_EXTENSIONS))
MAX_FILE_SIZE = 200 * 1024 * 1024  # 200MB


@router.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    original_filename = file.filename or ""

    if not original_filename:
        raise HTTPException(status_code=400, detail="파일명이 없습니다.")

    file_extension = Path(original_filename).suffix.lower()

    if file_extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"지원하지 않는 파일 형식입니다. {SUPPORTED_LABEL} 만 지원합니다.",
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    save_filename = f"{uuid4()}{file_extension}"
    save_path = UPLOAD_DIR / save_filename

    total_size = 0

    try:
        with open(save_path, "wb") as buffer:
            while True:
                chunk = await file.read(1024 * 1024)  # 1MB 단위로 읽기

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_FILE_SIZE:
                    buffer.close()
                    save_path.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"파일 크기가 너무 큽니다. "
                            f"최대 {MAX_FILE_SIZE // (1024 * 1024)}MB까지 업로드 가능합니다."
                        ),
                    )
                buffer.write(chunk)

        if total_size == 0:
            save_path.unlink(missing_ok=True)
            raise HTTPException(status_code=400, detail="빈 파일은 업로드할 수 없습니다.")

    except HTTPException:
        raise
    except Exception as error:
        save_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail=f"파일 저장 중 오류가 발생했습니다: {str(error)}",
        )

    job = create_job(
        original_filename=original_filename,
        saved_filename=save_filename,
        saved_path=str(save_path),
        file_extension=file_extension,
        content_type=file.content_type,
        size=total_size,
    )

    return {
        "message": "파일 업로드 성공",
        "job": job,
    }
