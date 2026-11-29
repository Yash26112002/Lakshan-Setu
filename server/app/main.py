"""FastAPI application entry point.

Mounts:
  /api  — JSON API routers
  /     — built React web app (web/dist), with index.html for client-side routes
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from .auth import ensure_demo_doctor
from .config import check_startup_settings, get_settings
from .db import create_db_and_tables, describe_database, get_engine, wait_for_database
from .routers import auth as auth_router
from .routers import config as config_router
from .routers import doctor as doctor_router
from .routers import eval as eval_router
from .routers import rx as rx_router
from .routers import sessions as sessions_router
from .routers import speech as speech_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    check_startup_settings()
    engine = get_engine()
    logging.getLogger("uvicorn.error").info(describe_database(engine))  # no password in this line
    wait_for_database(engine)  # exits with a clear message if the database cannot be reached
    create_db_and_tables()
    if get_settings().demo_doctor:
        with Session(get_engine()) as db:
            ensure_demo_doctor(db)
    yield


app = FastAPI(title="Lakshan Setu", version="0.2.0", lifespan=lifespan)

# ── API routers ───────────────────────────────────────────────────────────────
app.include_router(config_router.router, prefix="/api")
app.include_router(auth_router.router, prefix="/api")
app.include_router(sessions_router.router, prefix="/api")
app.include_router(doctor_router.router, prefix="/api")
app.include_router(speech_router.router, prefix="/api")
app.include_router(rx_router.router, prefix="/api")
app.include_router(eval_router.router, prefix="/api")


# ── Static web app ────────────────────────────────────────────────────────────
class SPAStaticFiles(StaticFiles):
    """Serve index.html for client-side routes such as /doctor/5 on reload."""

    async def get_response(self, path: str, scope):  # type: ignore[override]
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code == 404 and not path.startswith("api"):
                return await super().get_response("index.html", scope)
            raise


# Support both Docker (/app/web/dist) and local repo layout (<root>/web/dist).
_CANDIDATE_DISTS = [
    Path(__file__).parents[1] / "web" / "dist",
    Path(__file__).parents[2] / "web" / "dist",
]
_DIST = next((p for p in _CANDIDATE_DISTS if p.exists()), _CANDIDATE_DISTS[0])

if _DIST.exists():
    app.mount("/", SPAStaticFiles(directory=str(_DIST), html=True), name="web")
else:
    from fastapi.responses import HTMLResponse

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def _dev_root() -> HTMLResponse:
        return HTMLResponse(
            "<h1>Lakshan Setu — dev mode</h1>"
            "<p>Run <code>cd web && npm run build</code> to get the React app here, "
            "or start <code>npm run dev</code> and use port 5173.</p>"
            "<p><a href='/api/health'>/api/health</a> &nbsp;"
            "<a href='/docs'>/docs</a></p>"
        )
