"""current_user + require(cap) with a fake database/auth (no network)."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.core import deps
from app.main import create_app
from app.modules.privilege.schemas import Tier
from app.modules.privilege.service import redact

USERS: dict[str, dict[str, Any]] = {}


class FakeAuth:
    async def get_user(self, token: str) -> dict[str, Any] | None:
        u = USERS.get(token)
        return {"id": str(u["id"]), "email": f"{token}@x.com"} if u else None


class FakeDb:
    auth = FakeAuth()
    eula_pending = False

    async def fetchrow(self, sql: str, uid: Any) -> dict[str, Any] | None:
        return next((u for u in USERS.values() if str(u["id"]) == str(uid)), None)

    async def fetchval(self, sql: str, *args: Any) -> Any:
        return self.eula_pending  # the only fetchval current_user issues is the EULA check


def add(token: str, role: str, status: str = "active") -> None:
    USERS[token] = {"id": uuid4(), "role": role, "full_name": token, "account_status": status}


@pytest.fixture
async def api():  # noqa: ANN201
    deps.clear_user_cache()
    USERS.clear()
    fake = FakeDb()
    app = create_app()
    app.dependency_overrides[deps.get_db] = lambda: fake
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://t") as c:
        c.fake = fake  # type: ignore[attr-defined]
        yield c


def h(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_me_lists_capabilities_per_role(api: AsyncClient) -> None:
    add("t", "tenant")
    add("h", "host")
    tenant = (await api.get("/api/v1/me", headers=h("t"))).json()
    host = (await api.get("/api/v1/me", headers=h("h"))).json()
    assert "listing.create" not in tenant["capabilities"]
    assert "inquiry.send" in tenant["capabilities"]
    assert "listing.create" in host["capabilities"] and "inquiry.send" not in host["capabilities"]


async def test_tenant_calling_host_endpoint_is_403(api: AsyncClient) -> None:
    add("t", "tenant")
    res = await api.get("/api/v1/me/listings", headers=h("t"))
    assert res.status_code == 403 and res.json()["error"]["code"] == "auth.forbidden"


async def test_non_admin_cannot_reach_admin(api: AsyncClient) -> None:
    add("h", "host")
    assert (await api.get("/api/v1/admin/overview", headers=h("h"))).status_code == 403


async def test_missing_or_bad_token_is_401(api: AsyncClient) -> None:
    assert (await api.get("/api/v1/me")).status_code == 401
    assert (await api.get("/api/v1/me", headers=h("nobody"))).status_code == 401


@pytest.mark.parametrize("status", ["suspended", "blacklisted", "removed"])
async def test_restricted_accounts_are_rejected(api: AsyncClient, status: str) -> None:
    add("bad", "tenant", status)
    res = await api.get("/api/v1/me", headers=h("bad"))
    assert res.status_code == 403 and res.json()["error"]["code"] == "auth.account_blocked"


async def test_eula_required_blocks_data_but_not_me(api: AsyncClient) -> None:
    add("t", "tenant")
    api.fake.eula_pending = True  # type: ignore[attr-defined]
    blocked = await api.get("/api/v1/browse/listings", headers=h("t"))
    assert blocked.status_code == 403 and blocked.json()["error"]["code"] == "auth.eula_required"
    me = await api.get("/api/v1/me", headers=h("t"))
    assert me.status_code == 200 and me.json()["eula_required"] is True


def test_redact_tiers() -> None:
    row = {"id": 1, "name": "A", "phone": "017", "occupation": "student", "match_pct": 90.0}
    assert set(redact("person", row, None, Tier.PUBLIC)) == {"id", "name"}
    assert "phone" not in redact("person", row, None, Tier.MATCHED)
    assert "occupation" in redact("person", row, None, Tier.MATCHED)
    assert redact("person", row, None, Tier.CONNECTED)["phone"] == "017"
    assert redact("person", row, None, Tier.SELF) == row
