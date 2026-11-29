import logging
import os
from collections.abc import Generator
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import default_database_url, get_settings

logger = logging.getLogger("foms.db")

settings = get_settings()

_is_vercel = (
    "VERCEL" in os.environ
    or "VERCEL_ENV" in os.environ
    or "AWS_LAMBDA_FUNCTION_NAME" in os.environ
)


def _build_engine(db_url: str):
    is_sqlite = db_url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    engine_kwargs: dict[str, Any] = {
        "connect_args": connect_args,
        "pool_pre_ping": True,
    }
    if _is_vercel and not is_sqlite:
        engine_kwargs["poolclass"] = NullPool
    return create_engine(db_url, **engine_kwargs)


try:
    engine = _build_engine(settings.DATABASE_URL)
except Exception as exc:
    logger.error(
        "Invalid DATABASE_URL configuration (%s); falling back to local SQLite.",
        type(exc).__name__,
    )
    engine = _build_engine(default_database_url())

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency ensuring schema readiness and yielding a database session."""
    from app.main import ensure_db_ready

    try:
        ensure_db_ready()
    except SQLAlchemyError as exc:
        logger.exception("Database readiness check failed.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database service is currently unavailable. Check DATABASE_URL configuration.",
        ) from exc

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
