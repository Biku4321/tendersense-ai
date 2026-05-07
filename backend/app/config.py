from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    gemini_api_key: str = ""
    upload_dir: str = "./uploads"
    reports_dir: str = "./reports"
    app_env: str = "development"
    log_level: str = "INFO"
    max_file_size_mb: int = 50

    # OCR cloud fallback (optional)
    google_document_ai_project: str = ""
    google_document_ai_location: str = "us"
    google_document_ai_processor_id: str = ""

    class Config:
        env_file = ".env"
        extra = "ignore"

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def upload_path(self) -> Path:
        p = Path(self.upload_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def reports_path(self) -> Path:
        p = Path(self.reports_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p


settings = Settings()
