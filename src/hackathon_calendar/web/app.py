"""FastAPI app: serves the built React PWA plus the Clerk-guarded JSON API.

Lifespan starts the existing scheduler (and optionally the Telegram bot) in
the same process, so one container runs web + scheduler + bot — matching how
scripts/run.py runs the bot today, minus the web layer.
"""
from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from ..core.config import get_settings
from ..core.db import init_db
from .routes import router as api_router

log = logging.getLogger(__name__)

PACKAGE_DIR = Path(__file__).resolve().parent  # …/src/hackathon_calendar/web
DIST_DIR = (PACKAGE_DIR.parents[2] / "web" / "dist").resolve()  # repo/web/dist


class SPAStaticFiles(StaticFiles):
    """Serve web/dist and fall back to index.html for client-side routes.

    The React Router uses real paths (/people, /calendar, …). A plain
    StaticFiles mount 404s a hard refresh on those, so any path without a file
    extension (i.e. not an asset) is served the app shell instead. API routes
    never reach here — the /api router matches first.
    """

    async def get_response(self, path: str, scope):
        if "." not in Path(path).name:
            return await super().get_response("index.html", scope)
        return await super().get_response(path, scope)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    init_db()

    # Scheduler (discovery + reminders) already spawns its own thread — safe in
    # the same process as uvicorn.
    if settings.src_devpost or settings.src_devfolio or settings.src_unstop or settings.src_commudle:
        try:
            from ..scraper.scheduler import start_scheduler

            start_scheduler()
        except Exception as exc:  # noqa: BLE001
            log.warning("scheduler failed to start: %r", exc)

    # Optional Telegram bot poller in a background task (long-polling; needs only
    # outbound HTTPS). Guarded so `scripts/run_web_local.py` without a token runs.
    bot_task: asyncio.Task | None = None
    if settings.telegram_bot_token:
        try:
            from ..bot.main import build_app

            app = build_app()

            async def _run_bot():
                await app.initialize()
                await app.start()
                await app.updater.start_polling(allowed_updates=None, drop_pending_updates=True)

            bot_task = asyncio.create_task(_run_bot())
            log.info("telegram bot poller started")
        except Exception as exc:  # noqa: BLE001
            log.warning("bot failed to start: %r", exc)

    yield

    if bot_task is not None:
        bot_task.cancel()
    try:
        from ..scraper.scheduler import stop_scheduler

        stop_scheduler()
    except Exception:  # noqa: BLE001
        pass


def create_app() -> FastAPI:
    app = FastAPI(
        title="Hackathon Calendar",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Clerk/JWT-guarded API; same-origin PWA is the norm
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router)

    @app.get("/healthz", include_in_schema=False)
    def healthz():
        # Real readiness: don't report healthy if the SQLite engine can't answer
        # (a silently-wedged DB is the failure mode that actually takes this
        # app down). 503 lets the host restart/alert instead of routing traffic
        # at a half-dead process.
        try:
            from sqlalchemy import text

            from ..core.db import session_scope

            with session_scope() as s:
                s.execute(text("SELECT 1"))
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=503, detail=f"db unreachable: {exc}")
        return {"ok": True, "api": True, "db": True}

    # SPA static mount (web/dist) when the frontend has been built; otherwise the
    # API still works and the root returns {"detail": "Not Found"} which the UI
    # dev server (vite) proxies instead.
    #
    # Registered last so /healthz and the /api router win the route match — a
    # root mount would otherwise shadow them. SPAStaticFiles adds the
    # index.html fallback for client-side routes (hard refresh on /people, …).
    if DIST_DIR.exists():
        app.mount("/", SPAStaticFiles(directory=str(DIST_DIR), html=True), name="spa")

    return app


app = create_app()