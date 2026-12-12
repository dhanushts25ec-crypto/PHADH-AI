import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MAX_PDF_SIZE_BYTES = 500 * 1024 * 1024
MULTIPART_OVERHEAD_BYTES = 1024 * 1024


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "change-this-development-key")
    GOOGLE_CLOUD_VISION_API_KEY = os.getenv("GOOGLE_CLOUD_VISION_API_KEY", "").strip()
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'instance' / 'padhai.db').as_posix()}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", str(BASE_DIR / "uploads"))
    MAX_PDF_SIZE = MAX_PDF_SIZE_BYTES
    MAX_CONTENT_LENGTH = MAX_PDF_SIZE_BYTES + MULTIPART_OVERHEAD_BYTES
