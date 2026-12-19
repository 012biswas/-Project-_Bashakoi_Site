from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.core.errors import register_exception_handlers
from app.core.events import bus
from app.jobs import start_scheduler, stop_scheduler
from app.modules.admin.router import router as admin_router
from app.modules.analytics.router import router as analytics_router
from app.modules.analytics.service import ensure_snapshots
from app.modules.auth.router import limiter
from app.modules.auth.router import router as auth_router
from app.modules.browse.engagement import register_observers as register_browse_observers
from app.modules.browse.router import router as browse_router
from app.modules.chat.router import router as chat_router
from app.modules.chat.service import register_observers as register_chat_observers
from app.modules.compare.router import router as compare_router
from app.modules.listings.router import router as listings_router
from app.modules.map.router import router as map_router
from app.modules.privilege.router import router as privilege_router
from app.modules.ratings.router import router as ratings_router
from app.modules.transactions.router import router as transactions_router
from app.modules.users.router import router as users_router
from app.recommend.router import router as recommend_router
from app.recommend.service import register_observers as register_recommend_observers
from app.supabase_handler.handler import SupabaseHandler, get_db_handler


async def _rate_limited(_request: Request, _exc: Exception) -> JSONResponse:
    body = {"code": "rate_limited", "message": "Too many attempts. Try again in a minute."}
    return JSONResponse(status_code=429, content={"error": body})


def register_observers(db: SupabaseHandler) -> None:
    """One place where every module's event observers are attached (idempotent)."""
    bus.clear()
    register_browse_observers(db)
    register_chat_observers(db)
    register_recommend_observers(db)


async def _warm_up(db: SupabaseHandler) -> None:
    """Fill the area snapshot table once if empty. Never blocks startup on failure."""
    if db.pool is None:
        return
    try:
        await ensure_snapshots(db)
    except Exception:
        logging.getLogger("bashakoi").warning("could not create initial area snapshots")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    db = get_db_handler()
    await db.start()
    register_observers(db)
    await _warm_up(db)
    start_scheduler()
    try:
        yield
    finally:
        stop_scheduler()
        await db.stop()


def create_app() -> FastAPI:
    app = FastAPI(title="BashaKoi API", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limited)

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/db", tags=["health"])
    async def health_db() -> dict[str, object]:
        db = get_db_handler()
        ok = await db.ping()
        return {"status": "ok" if ok else "unavailable", "database": ok}

    prefix = "/api/v1"
    app.include_router(auth_router, prefix=prefix)
    app.include_router(privilege_router, prefix=prefix)
    app.include_router(users_router, prefix=prefix)
    app.include_router(listings_router, prefix=prefix)
    app.include_router(browse_router, prefix=prefix)
    app.include_router(chat_router, prefix=prefix)
    app.include_router(ratings_router, prefix=prefix)
    app.include_router(transactions_router, prefix=prefix)
    app.include_router(map_router, prefix=prefix)
    app.include_router(compare_router, prefix=prefix)
    app.include_router(analytics_router, prefix=prefix)
    app.include_router(admin_router, prefix=prefix)
    app.include_router(recommend_router, prefix=prefix)

    return app


app = create_app()
