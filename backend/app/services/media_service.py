from pathlib import Path

from app.services.audio_converter import extract_audio_to_storage
from app.services.job_store import get_job, save_job_extracted_audio


def ensure_transcription_source(job: dict) -> str:
    """전사에 사용할 오디오 경로를 반환한다.

    - 일반 음성: 원본 업로드 경로
    - 영상(video_upload): storage/audio/{job_id}.mp3 추출·캐시 (B)
    """
    job_id = job["job_id"]
    source_type = job.get("source_type", "file_upload")

    extracted_path = job.get("extracted_audio_path")
    if extracted_path and Path(extracted_path).exists():
        return extracted_path

    saved_path = job.get("saved_path")
    if not saved_path:
        raise ValueError("저장된 파일 경로가 없습니다.")

    if source_type != "video_upload":
        return saved_path

    output = extract_audio_to_storage(saved_path, job_id)
    updated = save_job_extracted_audio(job_id, str(output))

    if updated:
        return updated.get("extracted_audio_path") or str(output)

    return str(output)


def ensure_transcription_source_by_id(job_id: str) -> str:
    job = get_job(job_id)
    if not job:
        raise ValueError("작업 정보를 찾을 수 없습니다.")
    return ensure_transcription_source(job)
