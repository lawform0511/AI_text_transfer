from fastapi import APIRouter, HTTPException

from app.services.job_store import get_job

router = APIRouter(prefix="/api/jobs", tags=["Jobs"])


@router.get("/{job_id}")
def read_job(job_id: str):
    job = get_job(job_id)

    if not job:
        raise HTTPException(status_code=404, detail="작업 정보를 찾을 수 없습니다.")

    return job