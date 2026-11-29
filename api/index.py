import os
from pathlib import Path
import sys

# Ensure backend package is importable in Vercel Serverless runtime
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Vercel filesystem is read-only outside /tmp; default to /tmp when DATABASE_URL is unset
if "VERCEL" in os.environ:
    os.environ.setdefault("DATABASE_URL", "sqlite:////tmp/foms_demo.db")
    os.environ.setdefault("UPLOAD_DIR", "/tmp/foms_uploads")
    os.environ.setdefault("AUTO_SEED_DEMO_DATA", "true")
    os.environ.setdefault("ENVIRONMENT", "demo")

from app.main import app, ensure_db_ready  # noqa: E402

ensure_db_ready()
