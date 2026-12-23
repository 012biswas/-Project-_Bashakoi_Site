from __future__ import annotations

import time
from typing import Annotated, Any
from uuid import UUID

from fastapi import Depends, Header

from app.core.errors import Forbidden, Unauthorized
from app.core.pagination import PageParams
from app.modules.privilege.schemas import capabilities_for
from app.supabase_handler.handler import SupabaseHandler, get_db_handler

BLOCKED_STATUSES = {"suspended", "blacklisted", "removed"}
USER_CACHE_TTL = 30.0
_cache: dict[str, tuple[float, dict[str, Any]]] = {}


def clear_user_cache() -> None:
    _cache.clear()


async def get_db() -> SupabaseHandler:
    return get_db_handler()


async def _load_user(db: SupabaseHandler, authorization: str | None) -> dict[str, Any]:
    token = _bearer_token(authorization)
    hit = _cache.get(token)
    if hit and hit[0] > time.monotonic():
        return hit[1]

    auth_user = await db.auth.get_user(token)
    if auth_user is None:
        raise Unauthorized("auth.unauthorized", "Sign in required")
    row = await db.fetchrow(
        "select id, role, full_name, account_status from users where id = $1",
        auth_user["id"],
    )
    if row is None:
        raise Unauthorized("auth.unauthorized", "Account is not set up yet")
    if row["account_status"] in BLOCKED_STATUSES:
        raise Forbidden("auth.account_blocked", "This account is restricted")

    role = str(row["role"])
    user = {
        "id": row["id"],
        "role": role,
        "full_name": row["full_name"],
        "email": auth_user.get("email"),
        "capabilities": capabilities_for(role),
        "token": token,
    }
    _cache[token] = (time.monotonic() + USER_CACHE_TTL, user)
    return user


async def eula_pending(db: SupabaseHandler, user_id: UUID) -> bool:
    """True when a current EULA version exists that the user has not accepted."""
    return bool(
        await db.fetchval(
            """
            select exists (
              select 1 from eula_versions v
              where v.version = (select version from eula_versions
                                 where effective_from <= now()
                                 order by effective_from desc limit 1)
                and not exists (select 1 from eula_acceptances a
                                where a.user_id = $1 and a.version = v.version))
            """,
            user_id,
        )
    )


async def current_user_lenient(
    db: Annotated[SupabaseHandler, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
) -> dict[str, Any]:
    """Authenticated user without the EULA check (``/me``, ``/eula/accept``)."""
    return await _load_user(db, authorization)


async def current_user(
    db: Annotated[SupabaseHandler, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
) -> dict[str, Any]:
    """Verify the bearer token, load the users row, require the latest EULA."""
    user = await _load_user(db, authorization)
    if await eula_pending(db, user["id"]):
        raise Forbidden("auth.eula_required", "Please accept the latest terms to continue")
    return user


def _bearer_token(authorization: str | None) -> str:
    if not authorization:
        raise Unauthorized("auth.unauthorized", "Sign in required")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise Unauthorized("auth.unauthorized", "Sign in required")
    return token.strip()


def pagination_params(page: int = 1, page_size: int = 20) -> PageParams:
    return PageParams(page=max(page, 1), page_size=min(max(page_size, 1), 50))


UserId = UUID
