from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.services.batch_upload_config import (
    MAX_BATCH_FILES,
    classify_upload_file_kind,
    validate_batch_file_kinds,
)
from app.services.document_extraction_service import (
    MAX_DOCUMENT_FILES,
    SUPPORTED_DOCUMENT_FORMATS,
)
from app.services.job_store import (
    SOURCE_TYPES,
    create_batch_job,
    create_document_job,
    create_job,
)
from app.services.transcription_service import SUPPORTED_VIDEO_FORMATS
from app.services.upload_config import (
    ALLOWED_EXTENSIONS,
    MAX_FILE_SIZE,
    SUPPORTED_LABEL,
    UPLOAD_DIR,
)

router = APIRouter(prefix="/api", tags=["upload"])

DOCUMENT_SUPPORTED_LABEL = ", ".join(
    sorted(fmt.lstrip(".") for fmt in SUPPORTED_DOCUMENT_FORMATS)
)


async def _save_upload_files(
    *,
    files: list[UploadFile],
    job_id: str,
    require_document_only: bool,
) -> tuple[list[dict], list[str]]:
    saved_entries: list[dict] = []
    file_kinds: list[str] = []
    job_dir = UPLOAD_DIR / job_id

    job_dir.mkdir(parents=True, exist_ok=True)

    for index, upload in enumerate(files, start=1):
        original_filename = upload.filename or ""
        if not original_filename:
            raise HTTPException(
                status_code=400,
                detail=f"{index}번째 파일의 파일명이 없습니다.",
            )

        file_extension = Path(original_filename).suffix.lower()
        try:
            file_kind = classify_upload_file_kind(
                original_filename=original_filename,
                file_extension=file_extension,
            )
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error

        if require_document_only and file_kind != "document":
            raise HTTPException(
                status_code=400,
                detail=(
                    f"문서 업로드에는 PDF·DOCX만 가능합니다: "
                    f"{file_extension or '알 수 없음'}"
                ),
            )

        file_kinds.append(file_kind)

        save_filename = f"{uuid4().hex}{file_extension}"
        save_path = job_dir / save_filename
        total_size = 0

        with open(save_path, "wb") as buffer:
            while True:
                chunk = await upload.read(1024 * 1024)
                if not chunk:
                    break

                total_size += len(chunk)
                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=400,
                        detail=(
                            f"파일 크기가 너무 큽니다 ({original_filename}). "
                            f"최대 {MAX_FILE_SIZE // (1024 * 1024)}MB까지 업로드 가능합니다."
                        ),
                    )
                buffer.write(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail=f"빈 파일은 업로드할 수 없습니다: {original_filename}",
            )

        content_type = upload.content_type
        if file_kind == "document":
            content_type = content_type or SUPPORTED_DOCUMENT_FORMATS[file_extension]

        saved_entries.append(
            {
                "seq": index,
                "original_filename": original_filename,
                "saved_filename": save_filename,
                "storage_path": str(save_path),
                "extension": file_extension,
                "size_bytes": total_size,
                "content_type": content_type,
                "file_kind": file_kind,
            }
        )

    return saved_entries, file_kinds


def _cleanup_job_dir(job_dir: Path) -> None:
    if not job_dir.exists():
        return
    for path in job_dir.iterdir():
        path.unlink(missing_ok=True)
    job_dir.rmdir()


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


@router.post("/upload/documents")
async def upload_documents(
    files: list[UploadFile] = File(...),
):
    if not files:
        raise HTTPException(status_code=400, detail="업로드할 문서를 선택해주세요.")

    if len(files) > MAX_DOCUMENT_FILES:
        raise HTTPException(
            status_code=400,
            detail=f"문서는 최대 {MAX_DOCUMENT_FILES}개까지 업로드할 수 있습니다.",
        )

    saved_entries: list[dict] = []
    job_id = uuid4().hex
    job_dir = UPLOAD_DIR / job_id

    try:
        saved_entries, _kinds = await _save_upload_files(
            files=files,
            job_id=job_id,
            require_document_only=True,
        )
        job = create_document_job(files=saved_entries, job_id=job_id)

    except HTTPException:
        _cleanup_job_dir(job_dir)
        raise
    except Exception as error:
        _cleanup_job_dir(job_dir)
        raise HTTPException(
            status_code=500,
            detail=f"문서 저장 중 오류가 발생했습니다: {str(error)}",
        ) from error

    return {
        "message": "문서 업로드 성공",
        "job": job,
    }


@router.post("/upload/batch")
async def upload_batch(
    files: list[UploadFile] = File(...),
):
    if not files:
        raise HTTPException(status_code=400, detail="업로드할 파일을 선택해주세요.")

    if len(files) > MAX_BATCH_FILES:
        raise HTTPException(
            status_code=400,
            detail=f"파일은 최대 {MAX_BATCH_FILES}개까지 업로드할 수 있습니다.",
        )

    job_id = uuid4().hex
    job_dir = UPLOAD_DIR / job_id

    try:
        saved_entries, file_kinds = await _save_upload_files(
            files=files,
            job_id=job_id,
            require_document_only=False,
        )
        validate_batch_file_kinds(file_kinds)
        job = create_batch_job(files=saved_entries, job_id=job_id)

    except HTTPException:
        _cleanup_job_dir(job_dir)
        raise
    except ValueError as error:
        _cleanup_job_dir(job_dir)
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        _cleanup_job_dir(job_dir)
        raise HTTPException(
            status_code=500,
            detail=f"파일 저장 중 오류가 발생했습니다: {str(error)}",
        ) from error

    return {
        "message": "파일 업로드 성공",
        "job": job,
    }
