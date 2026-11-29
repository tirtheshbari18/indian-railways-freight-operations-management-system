import sys
from pathlib import Path

# Ensure backend/ is on sys.path even when invoked from repository root on Vercel
_BACKEND_DIR = Path(__file__).resolve().parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.main import app  # noqa: E402

__all__ = ["app"]
