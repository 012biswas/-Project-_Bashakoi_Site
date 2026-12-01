from __future__ import annotations

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any
from uuid import UUID


class AuthGateway:
    """Thin Supabase Auth admin/user flows. Wired in I1."""

    async def sign_up(self, *args: Any, **kwargs: Any) -> Any:
        raise NotImplementedError("I1: AuthGateway.sign_up")

    async def sign_in(self, *args: Any, **kwargs: Any) -> Any:
        raise NotImplementedError("I1: AuthGateway.sign_in")

    async def refresh(self, *args: Any, **kwargs: Any) -> Any:
        raise NotImplementedError("I1: AuthGateway.refresh")


class StorageGateway:
    """Thin Supabase Storage. Wired in I3+."""

    async def upload(self, bucket: str, path: str, data: bytes, mime: str) -> None:
        raise NotImplementedError("I3: StorageGateway.upload")

    async def signed_url(self, path: str) -> str:
        raise NotImplementedError("I3: StorageGateway.signed_url")

    async def delete(self, path: str) -> None:
        raise NotImplementedError("I3: StorageGateway.delete")


class SupabaseHandler:
    def __init__(self) -> None:
        self.pool: Any = None
        self.auth = AuthGateway()
        self.storage = StorageGateway()
        self._started = False

    async def start(self) -> None:
        """Create asyncpg pool. statement_cache_size=0 required for Supabase pooler."""
        # I0: leave pool unset until DATABASE_URL is configured.
        self._started = True

    async def stop(self) -> None:
        if self.pool is not None:
            await self.pool.close()
            self.pool = None
        self._started = False

    @asynccontextmanager
    async def tx(self, user_id: UUID | None = None) -> AsyncIterator[Any]:
        if self.pool is None:
            raise RuntimeError("Database pool not started")
        async with self.pool.acquire() as conn, conn.transaction():
            if user_id:
                await conn.execute(
                    "select set_config('request.jwt.claims', $1, true)",
                    json.dumps({"sub": str(user_id)}),
                )
            yield conn

    async def fetch(self, sql: str, *args: Any) -> list[dict[str, Any]]:
        if self.pool is None:
            raise RuntimeError("Database pool not started")
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(sql, *args)
            return [dict(r) for r in rows]

    async def fetchrow(self, sql: str, *args: Any) -> dict[str, Any] | None:
        if self.pool is None:
            raise RuntimeError("Database pool not started")
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(sql, *args)
            return dict(row) if row else None

    async def execute(self, sql: str, *args: Any) -> str:
        if self.pool is None:
            raise RuntimeError("Database pool not started")
        async with self.pool.acquire() as conn:
            return await conn.execute(sql, *args)

    async def ping(self) -> bool:
        if self.pool is None:
            return False
        try:
            await self.fetchrow("select 1 as ok")
            return True
        except Exception:
            return False


_handler = SupabaseHandler()


def get_db_handler() -> SupabaseHandler:
    return _handler
