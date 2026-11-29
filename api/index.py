"""Vercel entry point: the whole FastAPI backend as one Python function.

vercel.json sends every /api/* request here. The app itself lives in server/app, so that folder is put on the
import path first. Locally and in Docker nothing changes: they still run `uvicorn app.main:app` from server/.
"""
import sys
from pathlib import Path

_SERVER = Path(__file__).resolve().parents[1] / "server"
if str(_SERVER) not in sys.path:
    sys.path.insert(0, str(_SERVER))

from app.main import app  # noqa: E402,F401  (Vercel looks for a variable named `app`)
