"""One helper for creating in-app notifications (observers and services call this)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.supabase_handler.handler import SupabaseHandler


async def notify(
    db: SupabaseHandler,
    user_id: UUID,
    type_: str,
    title: str,
    body: str | None = None,
    payload: dict[str, Any] | None = None,
    conn: Any = None,
) -> None:
    sql = (
        "insert into notifications (user_id, type, title, body, payload) "
        "values ($1, $2::notification_type, $3, $4, $5)"
    )
    args = (user_id, type_, title, body, payload)
    if conn is not None:
        await conn.execute(sql, *args)
    else:
        await db.execute(sql, *args)
