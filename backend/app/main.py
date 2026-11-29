import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

import app.models as _models  # noqa: F401
from app.api.router import api_router
from app.core.config import get_settings
from app.db.base import Base
from app.db.seed import seed_demo_data
from app.db.session import SessionLocal, engine

logger = logging.getLogger("foms.app")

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
            except IntegrityError:
                db.rollback()
            except Exception:
                db.rollback()
                raise
            finally:
                db.close()
        _initialized = True


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        ensure_db_ready()
    except Exception:
        logger.exception("Startup database initialization deferred due to error.")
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
        allow_origin_regex=r"https://.*\.vercel\.app",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server exception: %s", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal server error occurred. Please retry."},
        )

    @app.get("/health", tags=["Health"])
    def health_check() -> dict[str, str | bool]:
        try:
            ensure_db_ready()
            db_status = "ready"
        except Exception:
            logger.exception("Health check database initialization failed.")
            db_status = "unavailable"
        return {
            "status": "ok" if db_status == "ready" else "degraded",
            "database": db_status,
            "environment": settings.ENVIRONMENT,
            "integration_mode": settings.INTEGRATION_MODE,
            "connected_to_fois": False,
        }

    app.include_router(api_router)
    return app


app = create_app()
