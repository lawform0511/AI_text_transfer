from collections.abc import Callable
import os
import sys
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from app.services.document_service import build_document, build_download_filename
from app.services.hwpx_service import build_hwp, build_hwpx
from app.services.job_store import get_job, load_job_from_disk

router = APIRouter(prefix="/api/jobs", tags=["Documents"])

MEDIA_TYPES = {
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "hwpx": "application/hwp+zip",
    "hwp": "application/x-hwp",
}

BUILDERS: dict[str, Callable[[dict], Path]] = {
    "docx": lambda job: build_document(job, "docx"),
    "pptx": lambda job: build_document(job, "pptx"),
    "hwpx": build_hwpx,
    "hwp": build_hwp,
}


@router.get("/{job_id}/download")
def download_document(job_id: str, format: str = Query(default="docx")):
    doc_format = format.lower()

    if doc_format not in BUILDERS:
        raise HTTPException(
            status_code=400,
            detail="지원하지 않는 형식입니다. docx, pptx, hwpx, hwp만 가능합니다.",
        )

    if doc_format == "hwp" and (
        sys.platform != "win32" or os.getenv("HWP_ENABLED", "true").lower() == "false"
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                "HWP 변환은 Windows + 한컴오피스(한글) 환경에서만 가능합니다. "
                "배포 서버에서는 DOCX 또는 HWPX를 사용하세요."
            ),
        )

    job = get_job(job_id) or load_job_from_disk(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="작업 정보를 찾을 수 없습니다.")

    if not job.get("transcript"):
        raise HTTPException(
            status_code=400,
            detail="문서를 만들 내용이 없습니다. 먼저 텍스트 변환을 완료하세요.",
        )

    try:
        output_path = BUILDERS[doc_format](job)
    except Exception as error:
        raise HTTPException(status_code=500, detail=f"문서 생성 실패: {error}")

    return FileResponse(
        path=str(output_path),
        media_type=MEDIA_TYPES[doc_format],
        filename=build_download_filename(job, doc_format),
    )
