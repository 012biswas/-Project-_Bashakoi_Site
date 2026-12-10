from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any
from uuid import UUID

from app.core.config import settings


class AuthGateway:
    """Supabase Auth admin/user flows. Uses the secret key client."""

    def __init__(self) -> None:
        self._client: Any = None

    def bind(self, client: Any) -> None:
        self._client = client

    def _require(self) -> Any:
        if self._client is None:
            raise RuntimeError("Supabase is not configured")
        return self._client

    async def create_user(
        self, email: str, password: str, role: str, full_name: str
    ) -> dict[str, Any]:
        client = self._require()

        def _call() -> Any:
            return client.auth.admin.create_user(
                {
                    "email": email,
                    "password": password,
                    "email_confirm": True,
                    "user_metadata": {"role": role, "full_name": full_name},
                }
            )

        res = await asyncio.to_thread(_call)
        user = res.user
        return {"id": str(user.id), "email": user.email}

    async def sign_in(self, email: str, password: str) -> dict[str, Any]:
        self._require()

        def _call() -> Any:
            client = _new_supabase_client()
            return client.auth.sign_in_with_password({"email": email, "password": password})

        res = await asyncio.to_thread(_call)
        session = res.session
        user = res.user
        if session is None or user is None or not session.access_token:
            raise RuntimeError("Supabase did not return a session")
        return {
            "access_token": session.access_token,
            "user_id": str(user.id),
            "email": user.email,
        }

    async def get_user(self, token: str) -> dict[str, Any] | None:
        client = self._require()

        def _call() -> Any:
            return client.auth.get_user(token)

        try:
            res = await asyncio.to_thread(_call)
        except Exception:
            return None
        user = getattr(res, "user", None)
        if user is None or getattr(user, "id", None) is None:
            return None
        return {"id": str(user.id), "email": getattr(user, "email", None)}


class StorageGateway:
    """Thin Supabase Storage wrapper."""

    def __init__(self) -> None:
        self._client: Any = None

    def bind(self, client: Any) -> None:
        self._client = client

    def _require(self) -> Any:
        if self._client is None:
            raise RuntimeError("Supabase is not configured")
        return self._client

    async def upload(self, bucket: str, path: str, data: bytes, mime: str) -> None:
        client = self._require()

        def _call() -> Any:
            return client.storage.from_(bucket).upload(
                path, data, file_options={"content-type": mime, "upsert": "true"}
            )

        await asyncio.to_thread(_call)

    async def signed_url(self, bucket: str, path: str, expires_in: int = 3600) -> str:
        client = self._require()

        def _call() -> Any:
            return client.storage.from_(bucket).create_signed_url(path, expires_in)

        res = await asyncio.to_thread(_call)
        if isinstance(res, dict):
            return str(res.get("signedURL") or res.get("signedUrl") or "")
        return ""

    async def delete(self, bucket: str, path: str) -> None:
        client = self._require()

        def _call() -> Any:
            return client.storage.from_(bucket).remove([path])

        await asyncio.to_thread(_call)


class SupabaseHandler:
    def __init__(self) -> None:
        self.pool: Any = None
        self.auth = AuthGateway()
        self.storage = StorageGateway()
        self._client: Any = None
        self._started = False

    async def start(self) -> None:
        """Create asyncpg pool and the secret-key Supabase client when configured."""
        if settings.database_url and self.pool is None:
            import asyncpg

            self.pool = await asyncpg.create_pool(
                settings.database_url,
                min_size=2,
                max_size=10,
                statement_cache_size=0,
            )
        if settings.supabase_url and settings.supabase_secret_key and self._client is None:
            self._client = _new_supabase_client()
            self.auth.bind(self._client)
            self.storage.bind(self._client)
        self._started = True

    async def stop(self) -> None:
        if self.pool is not None:
            await self.pool.close()
            self.pool = None
        self._client = None
        self.auth.bind(None)
        self.storage.bind(None)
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


def _new_supabase_client() -> Any:
    from supabase import ClientOptions, create_client

    return create_client(
        settings.supabase_url,
        settings.supabase_secret_key,
        options=ClientOptions(auto_refresh_token=False, persist_session=False),
    )


_handler = SupabaseHandler()


def get_db_handler() -> SupabaseHandler:
    return _handler
