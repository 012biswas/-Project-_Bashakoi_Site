"""Privilege helpers: require(cap) + redact()."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Annotated, Any

from fastapi import Depends

from app.core.deps import current_user
from app.core.errors import Forbidden
from app.modules.privilege.schemas import Cap, Tier


def require(cap: Cap) -> Callable[..., Awaitable[dict[str, Any]]]:
    async def _dependency(user: Annotated[dict[str, Any], Depends(current_user)]) -> dict[str, Any]:
        if cap.value not in user["capabilities"]:
            raise Forbidden("auth.forbidden", "You do not have permission to do that")
        return user

    return _dependency


def redact(kind: str, row: dict[str, Any], viewer: Any, tier: Tier) -> dict[str, Any]:
    """Drop fields the viewer is not allowed to see. Filled in when profile tiers ship."""
    raise NotImplementedError("redact fields by visibility tier")
