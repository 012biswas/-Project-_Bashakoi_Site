from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.errors import register_exception_handlers
from app.jobs import start_scheduler, stop_scheduler
from app.modules.admin.router import router as admin_router
from app.modules.analytics.router import router as analytics_router
from app.modules.auth.router import router as auth_router
from app.modules.browse.router import router as browse_router
from app.modules.chat.router import router as chat_router
from app.modules.compare.router import router as compare_router
from app.modules.listings.router import router as listings_router
from app.modules.map.router import router as map_router
from app.modules.privilege.router import router as privilege_router
from app.modules.ratings.router import router as ratings_router
from app.modules.transactions.router import router as transactions_router
from app.modules.users.router import router as users_router
from app.supabase_handler.handler import get_db_handler


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    db = get_db_handler()
    await db.start()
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

    return app


app = create_app()
