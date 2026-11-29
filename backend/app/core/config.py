import os
import tempfile
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_IS_VERCEL = "VERCEL" in os.environ or "VERCEL_ENV" in os.environ
_IS_READONLY_CWD = not os.access(os.getcwd(), os.W_OK)
_USE_TMP = _IS_VERCEL or _IS_READONLY_CWD
_TMP_DIR = Path(tempfile.gettempdir())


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

    DATABASE_URL: str = (
        f"sqlite:///{(_TMP_DIR / 'foms_demo.db').as_posix()}"
        if _USE_TMP
        else "sqlite:///./foms_demo.db"
    )

    SECRET_KEY: str = "dev-only-insecure-secret-change-in-production-64chars-minimum"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    UPLOAD_DIR: str = (
        (_TMP_DIR / "foms_uploads").as_posix() if _USE_TMP else "./uploads"
    )
    MAX_UPLOAD_MB: int = 5
    AUTO_SEED_DEMO_DATA: bool = True
    INTEGRATION_MODE: str = "mock_demo"

    @field_validator("DATABASE_URL")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Normalize postgres:// and postgresql:// URIs to psycopg v3 driver."""
        url = value.strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg://" + url[len("postgresql://") :]
        return url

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
