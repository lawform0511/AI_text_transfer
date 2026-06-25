from pathlib import Path
from uuid import uuid4
from app.services.job_store import create_job

from fastapi import APIRouter, File, UploadFile, HTTPException

router = APIRouter(prefix="/api", tags=["upload"])

# backend/app/routers/upload.py 기준으로 backend 폴더 경로
BASE_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BASE_DIR / "storage" / "uploads"

ALLOWED_EXTENSIONS = {
    ".mp3",
    ".wav",
    ".m4a",
    ".ogg",
    ".flac",
    ".aac",
    ".wma",
    ".aiff",
    ".ape",
    ".alac",
    ".opus",
    ".webm",
}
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
            detail=(
                "지원하지 않는 파일 형식입니다. "
                "mp3, wav, m4a, ogg, flac, aac, wma, aiff, ape, alac, opus, webm 만 지원합니다."
            ),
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
