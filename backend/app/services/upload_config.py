"""업로드 경로·용량·허용 확장자 (upload / sessions 라우터 공통)."""

from pathlib import Path

from app.services.transcription_service import SUPPORTED_UPLOAD_FORMATS

BASE_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BASE_DIR / "storage" / "uploads"
ALLOWED_EXTENSIONS = set(SUPPORTED_UPLOAD_FORMATS.keys())
SUPPORTED_LABEL = ", ".join(sorted(fmt.lstrip(".") for fmt in ALLOWED_EXTENSIONS))
MAX_FILE_SIZE = 200 * 1024 * 1024  # 200MB
