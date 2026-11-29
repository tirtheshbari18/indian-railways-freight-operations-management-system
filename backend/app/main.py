import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import app.models as _models  # noqa: F401
from app.api.router import api_router
from app.core.config import get_settings
from app.db.base import Base
from app.db.seed import seed_demo_data
from app.db.session import SessionLocal, engine

_init_lock = threading.Lock()
_initialized = False


def ensure_db_ready() -> None:
    """Idempotently initialize schema and seed demo records (safe for serverless cold starts)."""
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if _initialized:
            return
        settings = get_settings()
        Base.metadata.create_all(bind=engine)
        if settings.AUTO_SEED_DEMO_DATA:
            db = SessionLocal()
            try:
                seed_demo_data(db)
            finally:
                db.close()
        _initialized = True


@asynccontextmanager
async def lifespan(_: FastAPI):
    ensure_db_ready()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        description=(
            "Prototype Freight Operations Management System for Indian Railways domain "
            "demonstration. Uses synthetic demo data only; NOT connected to FOIS or CRIS."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", tags=["Health"])
    def health_check() -> dict[str, str | bool]:
        ensure_db_ready()
        return {
            "status": "ok",
            "environment": settings.ENVIRONMENT,
            "integration_mode": settings.INTEGRATION_MODE,
            "connected_to_fois": False,
        }

    app.include_router(api_router)
    return app


app = create_app()
