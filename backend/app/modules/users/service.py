"""Profile and settings logic."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.errors import NotFound, map_db_error
from app.modules.users.schemas import (
    ProfileResponse,
    ProfileUpdate,
    SettingsResponse,
    SettingsUpdate,
)
from app.supabase_handler.handler import SupabaseHandler


async def get_profile(db: SupabaseHandler, user_id: UUID) -> ProfileResponse:
    row = await db.fetchrow(
        """
        select u.id, u.role, u.full_name, u.display_name, u.phone, u.bio,
               t.gender, t.occupation, t.household_type, t.household_size,
               t.has_children, t.has_pets, t.smokes,
               h.provider_type
        from users u
        left join tenants t on t.user_id = u.id
        left join hosts h on h.user_id = u.id
        where u.id = $1
        """,
        user_id,
    )
    if row is None:
        raise NotFound("user.not_found", "Profile not found")
    return ProfileResponse.model_validate(row)


async def update_profile(
    db: SupabaseHandler, user_id: UUID, role: str, body: ProfileUpdate
) -> ProfileResponse:
    data = body.model_dump(exclude_unset=True)
    if "phone" in data and data["phone"] == "":
        data["phone"] = None

    user_fields = {k: data[k] for k in ("full_name", "display_name", "phone", "bio") if k in data}
    tenant_keys = (
        "gender",
        "occupation",
        "household_type",
        "household_size",
        "has_children",
        "has_pets",
        "smokes",
    )
    tenant_fields = {k: data[k] for k in tenant_keys if k in data}
    host_fields = {k: data[k] for k in ("provider_type",) if k in data}

    try:
        async with db.tx(user_id) as conn:
            if user_fields:
                await _update_cols(conn, "users", "id", user_id, user_fields)
            if role == "tenant" and tenant_fields:
                await _update_cols(conn, "tenants", "user_id", user_id, tenant_fields)
            if role == "host" and host_fields:
                await _update_cols(conn, "hosts", "user_id", user_id, host_fields)
    except Exception as exc:
        raise map_db_error(exc) from exc

    return await get_profile(db, user_id)


async def get_settings(db: SupabaseHandler, user_id: UUID) -> SettingsResponse:
    row = await db.fetchrow(
        """
        select theme, language, email_notifications, push_notifications
        from user_settings
        where user_id = $1
        """,
        user_id,
    )
    if row is None:
        return SettingsResponse()
    return SettingsResponse.model_validate(row)


async def update_settings(
    db: SupabaseHandler, user_id: UUID, body: SettingsUpdate
) -> SettingsResponse:
    fields = body.model_dump(exclude_unset=True)
    if not fields:
        return await get_settings(db, user_id)
    try:
        async with db.tx(user_id) as conn:
            await conn.execute(
                "insert into user_settings (user_id) values ($1) on conflict do nothing",
                user_id,
            )
            await _update_cols(conn, "user_settings", "user_id", user_id, fields)
    except Exception as exc:
        raise map_db_error(exc) from exc
    return await get_settings(db, user_id)


async def _update_cols(
    conn: Any, table: str, pk: str, pk_val: UUID, fields: dict[str, Any]
) -> None:
    sets = ", ".join(f"{col} = ${i + 2}" for i, col in enumerate(fields))
    await conn.execute(f"update {table} set {sets} where {pk} = $1", pk_val, *fields.values())
