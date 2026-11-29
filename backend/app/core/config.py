import os
import tempfile
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_IS_VERCEL = (
    "VERCEL" in os.environ
    or "VERCEL_ENV" in os.environ
    or "AWS_LAMBDA_FUNCTION_NAME" in os.environ
)
_IS_READONLY_CWD = not os.access(os.getcwd(), os.W_OK)
_USE_TMP = _IS_VERCEL or _IS_READONLY_CWD
_TMP_DIR = Path(tempfile.gettempdir())


def default_database_url() -> str:
    if _USE_TMP:
        return f"sqlite:///{(_TMP_DIR / 'foms_demo.db').as_posix()}"
    return "sqlite:///./foms_demo.db"


def default_upload_dir() -> str:
    if _USE_TMP:
        return (_TMP_DIR / "foms_uploads").as_posix()
    return "./uploads"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Freight Operations Management System (Demo Prototype)"
    ENVIRONMENT: str = "demo" if _IS_VERCEL else "development"
    DEBUG: bool = not _IS_VERCEL

    DATABASE_URL: str = default_database_url()

    SECRET_KEY: str = "dev-only-insecure-secret-change-in-production-64chars-minimum"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    UPLOAD_DIR: str = default_upload_dir()
    MAX_UPLOAD_MB: int = 5
    AUTO_SEED_DEMO_DATA: bool = True
    INTEGRATION_MODE: str = "mock_demo"

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str | None) -> str:
        """Fallback to default SQLite on empty string and normalize postgres schemes."""
        if not value or not str(value).strip():
            return default_database_url()
        url = str(value).strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg://" + url[len("postgresql://") :]
        return url

    @field_validator("UPLOAD_DIR", mode="before")
    @classmethod
    def normalize_upload_dir(cls, value: str | None) -> str:
        if not value or not str(value).strip():
            return default_upload_dir()
        return str(value).strip()

    @field_validator("SECRET_KEY", mode="before")
    @classmethod
    def normalize_secret_key(cls, value: str | None) -> str:
        if not value or not str(value).strip():
            return "dev-only-insecure-secret-change-in-production-64chars-minimum"
        return str(value).strip()

    @field_validator("MAX_UPLOAD_MB")
    @classmethod
    def validate_upload_mb(cls, value: int) -> int:
        if value < 1 or value > 50:
            raise ValueError("MAX_UPLOAD_MB must be between 1 and 50")
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
