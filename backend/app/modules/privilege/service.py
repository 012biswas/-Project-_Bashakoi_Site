"""Privilege helpers: ``require(cap)`` dependency factory and ``redact()`` by visibility tier."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Annotated, Any

from fastapi import Depends

from app.core.deps import current_user
from app.core.errors import Forbidden
from app.modules.privilege.schemas import Cap, Tier

_PUBLIC = {"id", "role", "name", "avatar_url", "bio", "is_verified", "rating", "rating_count"}
_MATCHED = _PUBLIC | {
    "occupation",
    "household_type",
    "has_pets",
    "has_children",
    "smokes",
    "match_pct",
    "breakdown",
}
_CONNECTED = _MATCHED | {"phone", "gender", "household_size"}

# kind -> tier -> allowed fields. None means "everything".
FIELDS: dict[str, dict[Tier, set[str] | None]] = {
    "person": {
        Tier.PUBLIC: _PUBLIC,
        Tier.MATCHED: _MATCHED,
        Tier.CONNECTED: _CONNECTED,
        Tier.SELF: None,
        Tier.ADMIN: None,
    }
}


def require(cap: Cap) -> Callable[..., Awaitable[dict[str, Any]]]:
    async def _dependency(user: Annotated[dict[str, Any], Depends(current_user)]) -> dict[str, Any]:
        if cap.value not in user["capabilities"]:
            raise Forbidden("auth.forbidden", "You do not have permission to do that")
        return user

    return _dependency


def has_cap(user: dict[str, Any], cap: Cap) -> bool:
    return cap.value in user["capabilities"]


def redact(kind: str, row: dict[str, Any], viewer: Any, tier: Tier) -> dict[str, Any]:
    """Return ``row`` limited to the fields the ``tier`` may see. Applied in services only."""
    allowed = FIELDS[kind][tier]
    if allowed is None:
        return dict(row)
    return {k: v for k, v in row.items() if k in allowed}


async def tier_for(db: Any, viewer: dict[str, Any], target_id: Any, role: str) -> Tier:
    """Highest tier the viewer earns for ``target_id`` (self > admin > connected > public)."""
    if viewer["id"] == target_id:
        return Tier.SELF
    if has_cap(viewer, Cap.ADMIN):
        return Tier.ADMIN
    connected = await db.fetchval(
        """
        select exists (
          select 1 from chat_conversations
          where (tenant_id = $1 and host_id = $2) or (tenant_id = $2 and host_id = $1))
        """,
        viewer["id"],
        target_id,
    )
    return Tier.CONNECTED if connected else Tier.PUBLIC
