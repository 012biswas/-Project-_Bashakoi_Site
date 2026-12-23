"""SQL for auth: users lookup and EULA."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.supabase_handler.handler import SupabaseHandler


async def get_user_row(db: SupabaseHandler, user_id: str | UUID) -> dict[str, Any] | None:
    return await db.fetchrow(
        "select id, role, full_name, account_status from users where id = $1", user_id
    )


async def current_eula(db: SupabaseHandler) -> dict[str, Any] | None:
    return await db.fetchrow(
        """
        select version, document_url, effective_from from eula_versions
        where effective_from <= now() order by effective_from desc limit 1
        """
    )


async def eula_exists(db: SupabaseHandler, version: str) -> bool:
    return bool(
        await db.fetchval("select exists(select 1 from eula_versions where version=$1)", version)
    )


async def accept_eula(db: SupabaseHandler, user_id: str | UUID, version: str) -> None:
    await db.execute(
        "insert into eula_acceptances (user_id, version) values ($1, $2) on conflict do nothing",
        user_id,
        version,
    )
