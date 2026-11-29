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

from .auth import ensure_demo_doctor, purge_stale_tokens
from .config import check_startup_settings, get_settings
from .db import create_db_and_tables, describe_database, get_engine, wait_for_database
from .routers import auth as auth_router
from .routers import config as config_router
from .routers import doctor as doctor_router
from .routers import eval as eval_router
from .routers import rx as rx_router
from .routers import sessions as sessions_router
from .routers import speech as speech_router
from .security import BodyLimitMiddleware, SecurityHeadersMiddleware


@asynccontextmanager
async def lifespan(_app: FastAPI):
    check_startup_settings()
    engine = get_engine()
    logging.getLogger("uvicorn.error").info(describe_database(engine))  # no password in this line
    wait_for_database(engine)  # exits with a clear message if the database cannot be reached
    if get_settings().skip_db_init:
        # Serverless hosts start many short-lived instances: set the database up once per deploy instead
        # (python scripts/init_db.py), not on every cold start.
        logging.getLogger("uvicorn.error").info("SKIP_DB_INIT is on: not creating tables at startup.")
        yield
        return
    create_db_and_tables()
    with Session(engine) as db:
        removed = purge_stale_tokens(db)  # expired sign-ins, and plain-text ones from older builds
        if removed:
            logging.getLogger("uvicorn.error").info("Removed %d expired or old-format sign-in tokens.", removed)
    if get_settings().demo_doctor:
        with Session(get_engine()) as db:
            ensure_demo_doctor(db)
    yield


# ── Static web app ────────────────────────────────────────────────────────────
class SPAStaticFiles(StaticFiles):
    """Serve index.html for client-side routes such as /doctor/5 on reload."""

    async def get_response(self, path: str, scope):  # type: ignore[override]
        try:
            response = await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code == 404 and not path.startswith("api"):
                response = await super().get_response("index.html", scope)
            else:
                raise
        # Pages (index.html, and the stand-in for any address that is not a file) are re-checked every time.
        # Without this a browser may keep the stand-in page for, say, /founders/photo.jpg and keep showing the
        # site there long after the photo has been added. Files with hashed names (the JS and CSS) stay cacheable.
        if response.media_type == "text/html":
            response.headers["Cache-Control"] = "no-cache"
        return response


# Support both Docker (/app/web/dist) and local repo layout (<root>/web/dist).
_CANDIDATE_DISTS = [
    Path(__file__).parents[1] / "web" / "dist",
    Path(__file__).parents[2] / "web" / "dist",
]
_DIST = next((p for p in _CANDIDATE_DISTS if p.exists()), _CANDIDATE_DISTS[0])


def create_app() -> FastAPI:
    """Build the app. A function so the settings are read when it is called (tests build it in production mode)."""
    production = get_settings().is_production
    app = FastAPI(
        title="Lakshan Setu",
        version="0.2.0",
        lifespan=lifespan,
        # The interactive API docs describe every route to anyone who asks: off in production.
        docs_url=None if production else "/docs",
        redoc_url=None if production else "/redoc",
        openapi_url=None if production else "/openapi.json",
    )
    # The last one added is the outermost: the browser protections are on every answer, including a refusal.
    app.add_middleware(BodyLimitMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)

    # ── API routers ───────────────────────────────────────────────────────────
    for router_module in (config_router, auth_router, sessions_router, doctor_router, speech_router, rx_router, eval_router):
        app.include_router(router_module.router, prefix="/api")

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

    return app


app = create_app()
