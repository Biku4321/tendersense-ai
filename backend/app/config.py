from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    gemini_api_key: str = ""
    app_env: str = "development"
    log_level: str = "INFO"
    max_file_size_mb: int = 50
    upload_dir: str = "./uploads"
    reports_dir: str = "./reports"
    frontend_url: str = "http://localhost:5173"

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/tendersense"

    secret_key: str = "change-this-in-production-use-secrets-token-hex-32"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    redis_url: str = "redis://localhost:6379/0"

    s3_enabled: bool = False
    s3_bucket_name: str = "tendersense-uploads"
    s3_access_key: str = ""
    s3_secret_key: str = ""
    s3_region: str = "auto"
    s3_endpoint_url: str = ""

    sendgrid_api_key: str = ""
    email_from: str = "noreply@tendersense.ai"

    sentry_dsn: str = ""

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
