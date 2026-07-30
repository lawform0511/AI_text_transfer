from fastapi import APIRouter, HTTPException, Query

from app.services.job_store import SOURCE_TYPES, get_job, list_jobs

router = APIRouter(prefix="/api/jobs", tags=["Jobs"])


@router.get("")
def read_jobs(
    source_type: str | None = Query(
        default=None,
        description="file_upload | browser_record | video_upload",
    ),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    if source_type and source_type not in SOURCE_TYPES:
        raise HTTPException(
            status_code=400,
            detail="source_type은 file_upload, browser_record, video_upload, document_upload, batch_upload만 가능합니다.",
        )

    try:
        return list_jobs(source_type=source_type, limit=limit, offset=offset)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/{job_id}")
def read_job(job_id: str):
    job = get_job(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="작업 정보를 찾을 수 없습니다.")

    return job
