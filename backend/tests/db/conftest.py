"""Fixtures for tests that need a real (throwaway!) Postgres with 000_schema.sql applied.

Run:  TEST_DATABASE_URL=postgresql://... uv run pytest -m db
WARNING: teardown TRUNCATEs transactional tables and deletes accounts named test-*@example.com.
Never point this at a database holding real data.
"""

from __future__ import annotations

import base64
import json
import os
from typing import Any
from uuid import UUID, uuid4

import asyncpg
import pytest
from httpx import ASGITransport, AsyncClient

from app.core import deps
from app.core.config import settings
from app.main import create_app, register_observers
from app.modules.listings import service as listings_service
from app.modules.privilege.schemas import capabilities_for
from app.supabase_handler import handler as handler_mod
from app.supabase_handler.handler import SupabaseHandler, get_db_handler

pytestmark = pytest.mark.db

TRUNCATE = (
    "ratings, rating_scores, user_reputation, tenancies, bookings, chat_messages, "
    "chat_conversations, inquiries, favorite_listings, saved_searches, notifications, "
    "listing_events, listing_metrics, recommendations, reports, moderation_actions, audit_log, "
    "verification_requests, comparison_sets, listing_state_history, listings, properties, "
    "data_collection_batches, user_blocks, tenant_preferences, host_tenant_preferences"
)


class FakeStorage:
    def __init__(self) -> None:
        self.objects: dict[tuple[str, str], bytes] = {}

    async def upload(self, bucket: str, path: str, data: bytes, mime: str) -> None:
        self.objects[(bucket, path)] = data

    async def signed_url(self, bucket: str, path: str, expires_in: int = 3600) -> str:
        return f"https://signed.test/{bucket}/{path}"

    async def delete(self, bucket: str, path: str) -> None:
        self.objects.pop((bucket, path), None)

    async def download(self, bucket: str, path: str) -> bytes:
        return self.objects[(bucket, path)]


class FakeAuth:
    """Tokens are just user ids; lets tests exercise the real ``current_user``."""

    async def get_user(self, token: str) -> dict[str, Any] | None:
        return {"id": token, "email": "x@example.com"}


@pytest.fixture
async def db(monkeypatch: pytest.MonkeyPatch):  # noqa: ANN201
    monkeypatch.setattr(
        settings, "chat_keys", json.dumps({"1": base64.b64encode(b"k" * 32).decode()})
    )
    monkeypatch.setattr(settings, "chat_active_key_version", 1)
    handler: SupabaseHandler = get_db_handler()
    handler.pool = await asyncpg.create_pool(
        os.environ["TEST_DATABASE_URL"],
        min_size=1,
        max_size=5,
        statement_cache_size=0,
        init=handler_mod._register_json_codecs,
    )
    handler.storage = FakeStorage()  # type: ignore[assignment]
    handler.auth = FakeAuth()  # type: ignore[assignment]
    register_observers(handler)
    deps.clear_user_cache()
    listings_service.clear_reference_cache()
    await handler.execute(f"truncate {TRUNCATE} cascade")
    yield handler
    await handler.execute(f"truncate {TRUNCATE} cascade")
    await handler.execute("delete from auth.users where email like 'test-%@example.com'")
    await handler.pool.close()
    handler.pool = None


class Api:
    """HTTP client acting as one user (token = user id, validated by FakeAuth)."""

    def __init__(self, app: Any, user: dict[str, Any]) -> None:
        self.user = user
        self.id: UUID = user["id"]
        self._c = AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://t",
            headers={"Authorization": f"Bearer {user['id']}"},
        )

    async def __aenter__(self) -> Api:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self._c.aclose()

    def __getattr__(self, name: str) -> Any:
        return getattr(self._c, name)


@pytest.fixture
def app(db: SupabaseHandler):  # noqa: ANN201
    return create_app()


@pytest.fixture
async def make_user(db: SupabaseHandler, app: Any):  # noqa: ANN201
    created: list[Api] = []

    async def factory(role: str = "tenant", **tenant_fields: Any) -> Api:
        uid = uuid4()
        await db.execute(
            "insert into auth.users (id, email, raw_user_meta_data, aud, role) "
            "values ($1, $2, $3, 'authenticated', 'authenticated')",
            uid,
            f"test-{uid}@example.com",
            {"role": "host" if role == "host" else "tenant", "full_name": f"Test {role}"},
        )
        if role == "admin":
            await db.execute("update users set role = 'admin' where id = $1", uid)
        for col, val in tenant_fields.items():
            await db.execute(f"update tenants set {col} = $2 where user_id = $1", uid, val)
        user = {"id": uid, "role": role, "capabilities": capabilities_for(role)}
        api = Api(app, user)
        created.append(api)
        return api

    yield factory
    for api in created:
        await api._c.aclose()


LISTING = {
    "title": "Sunny 2 bed flat",
    "monthly_rent": 22000,
    "type_id": 1,
    "address_line": "Road 5, Mirpur",
    "bedrooms": 2,
    "bathrooms": 2,
    "size_sqft": 900,
    "latitude": 23.8223,
    "longitude": 90.3654,
}


@pytest.fixture
def make_listing():  # noqa: ANN201
    async def factory(host: Api, publish: bool = True, **over: Any) -> str:
        res = await host.post("/api/v1/listings", json={**LISTING, **over})
        assert res.status_code == 200, res.text
        lid = res.json()["listing_id"]
        if publish:
            st = await host.post(f"/api/v1/listings/{lid}/state", json={"to": "available"})
            assert st.status_code == 200, st.text
        return lid

    return factory
