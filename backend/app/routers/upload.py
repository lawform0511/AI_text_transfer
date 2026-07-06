from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.services.job_store import SOURCE_TYPES, create_job
from app.services.transcription_service import SUPPORTED_UPLOAD_FORMATS, SUPPORTED_VIDEO_FORMATS

router = APIRouter(prefix="/api", tags=["upload"])

BASE_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BASE_DIR / "storage" / "uploads"

ALLOWED_EXTENSIONS = set(SUPPORTED_UPLOAD_FORMATS.keys())
SUPPORTED_LABEL = ", ".join(sorted(fmt.lstrip(".") for fmt in ALLOWED_EXTENSIONS))
MAX_FILE_SIZE = 200 * 1024 * 1024  # 200MB


def _resolve_source_type(form_source_type: str, file_extension: str) -> str:
    if form_source_type == "browser_record":
        return "browser_record"
    if file_extension.lower() in SUPPORTED_VIDEO_FORMATS:
        return "video_upload"
    if form_source_type == "video_upload":
        return "video_upload"
    return "file_upload"


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    source_type: str = Form(default="file_upload"),
    recording_duration_sec: int | None = Form(default=None),
):
    if source_type not in SOURCE_TYPES:
        raise HTTPException(
            status_code=400,
            detail="source_type은 file_upload, browser_record, video_upload만 가능합니다.",
        )

    if source_type != "browser_record":
        recording_duration_sec = None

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
                chunk = await file.read(1024 * 1024)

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
        ) from error

    resolved_source_type = _resolve_source_type(source_type, file_extension)

    try:
        job = create_job(
            original_filename=original_filename,
            saved_filename=save_filename,
            saved_path=str(save_path),
            file_extension=file_extension,
            content_type=file.content_type,
            size=total_size,
            source_type=resolved_source_type,
            recording_duration_sec=recording_duration_sec,
        )
    except ValueError as error:
        save_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(error)) from error

    return {
        "message": "파일 업로드 성공",
        "job": job,
    }
