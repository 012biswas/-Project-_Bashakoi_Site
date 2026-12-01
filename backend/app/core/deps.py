from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import Depends

from app.core.pagination import PageParams
from app.supabase_handler.handler import SupabaseHandler, get_db_handler


async def get_db() -> SupabaseHandler:
    return get_db_handler()


async def current_user(
    db: SupabaseHandler = Depends(get_db),
) -> dict[str, Any]:
    """Verify JWT → load users row. Implemented in I1."""
    raise NotImplementedError("I1: current_user JWT verification")


def pagination_params(page: int = 1, page_size: int = 20) -> PageParams:
    return PageParams(page=page, page_size=page_size)


# Placeholder type for later typed user models
UserId = UUID
