from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

from fastapi import Depends, Header

from app.core.errors import Forbidden, Unauthorized
from app.core.pagination import PageParams
from app.modules.privilege.schemas import ROLE_CAPS
from app.supabase_handler.handler import SupabaseHandler, get_db_handler

BLOCKED_STATUSES = {"suspended", "blacklisted", "removed"}


async def get_db() -> SupabaseHandler:
    return get_db_handler()


async def current_user(
    db: Annotated[SupabaseHandler, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
) -> dict[str, Any]:
    """Verify the bearer token with Supabase, then load the users row."""
    token = _bearer_token(authorization)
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
    capabilities = sorted(cap.value for cap in ROLE_CAPS.get(role, set()))
    return {
        "id": row["id"],
        "role": role,
        "full_name": row["full_name"],
        "email": auth_user.get("email"),
        "capabilities": capabilities,
    }


def _bearer_token(authorization: str | None) -> str:
    if not authorization:
        raise Unauthorized("auth.unauthorized", "Sign in required")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise Unauthorized("auth.unauthorized", "Sign in required")
    return token.strip()


def pagination_params(page: int = 1, page_size: int = 20) -> PageParams:
    return PageParams(page=page, page_size=page_size)


UserId = UUID
