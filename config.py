import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MAX_PDF_SIZE_BYTES = 500 * 1024 * 1024
MULTIPART_OVERHEAD_BYTES = 1024 * 1024


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "change-this-development-key")
    GOOGLE_CLOUD_VISION_API_KEY = os.getenv("GOOGLE_CLOUD_VISION_API_KEY", "").strip()
    persistent_dir = os.getenv("PERSISTENT_DATA_DIR", "").strip()
    persistent_path = Path(persistent_dir) if persistent_dir else BASE_DIR
    database_file = (
        persistent_path / "padhai.db"
        if persistent_dir
        else persistent_path / "instance" / "padhai.db"
    )
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", f"sqlite:///{database_file.as_posix()}")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.getenv(
        "UPLOAD_FOLDER",
        str(persistent_path / ("uploads" if persistent_dir else "uploads")),
    )
    MAX_PDF_SIZE = MAX_PDF_SIZE_BYTES
    MAX_CONTENT_LENGTH = MAX_PDF_SIZE_BYTES + MULTIPART_OVERHEAD_BYTES
