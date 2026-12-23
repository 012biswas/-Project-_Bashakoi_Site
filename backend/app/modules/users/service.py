"""Profile, settings, preferences, blocks, tiered person view and dashboard summary."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.errors import NotFound, Unprocessable, map_db_error
from app.core.events import PREFERENCES_CHANGED, bus
from app.modules.privilege.schemas import Tier
from app.modules.privilege.service import redact, tier_for
from app.modules.users import repo
from app.modules.users.schemas import (
    BlockedUser,
    DashboardResponse,
    HostPreferences,
    PersonProfile,
    PreferencesPayload,
    ProfileResponse,
    ProfileUpdate,
    SettingsResponse,
    SettingsUpdate,
    TenantPreferences,
)
from app.supabase_handler.handler import SupabaseHandler

_USER_KEYS = ("full_name", "display_name", "phone", "bio")


async def get_profile(db: SupabaseHandler, user_id: UUID) -> ProfileResponse:
    row = await repo.get_profile_row(db, user_id)
    if row is None:
        raise NotFound("user.not_found", "Profile not found")
    return ProfileResponse.model_validate(row)


async def update_profile(
    db: SupabaseHandler, user_id: UUID, role: str, body: ProfileUpdate
) -> ProfileResponse:
    data = body.model_dump(exclude_unset=True)
    if data.get("phone") == "":
        data["phone"] = None
    try:
        async with db.tx(user_id) as conn:
            await repo.UsersRepo(db).update(user_id, data, conn)
            if role == "tenant":
                await repo.TenantsRepo(db).update(user_id, data, conn)
            elif role == "host":
                await repo.HostsRepo(db).update(user_id, data, conn)
    except Exception as exc:
        raise map_db_error(exc) from exc
    return await get_profile(db, user_id)


async def get_settings(db: SupabaseHandler, user_id: UUID) -> SettingsResponse:
    row = await repo.SettingsRepo(db).get(user_id)
    return SettingsResponse.model_validate(row) if row else SettingsResponse()


async def update_settings(
    db: SupabaseHandler, user_id: UUID, body: SettingsUpdate
) -> SettingsResponse:
    fields = body.model_dump(exclude_unset=True)
    if fields:
        await repo.SettingsRepo(db).upsert({"user_id": user_id, **fields}, "user_id")
    return await get_settings(db, user_id)


async def get_preferences(db: SupabaseHandler, user: dict[str, Any]) -> PreferencesPayload:
    uid = user["id"]
    if user["role"] == "host":
        row = await repo.HostPrefsRepo(db).get(uid)
        return PreferencesPayload(host=HostPreferences.model_validate(row or {}))
    if user["role"] == "tenant":
        row = await repo.TenantPrefsRepo(db).get(uid) or {}
        links = await repo.tenant_pref_links(db, uid)
        return PreferencesPayload(tenant=TenantPreferences.model_validate({**row, **links}))
    return PreferencesPayload()


async def put_preferences(
    db: SupabaseHandler, user: dict[str, Any], body: PreferencesPayload
) -> PreferencesPayload:
    uid, role = user["id"], user["role"]
    try:
        if role == "tenant" and body.tenant is not None:
            p = body.tenant
            data = p.model_dump(exclude={"area_ids", "type_ids", "amenity_ids"})
            async with db.tx(uid) as conn:
                await repo.TenantPrefsRepo(db).upsert({"tenant_id": uid, **data}, "tenant_id", conn)
                await repo.replace_tenant_links(conn, uid, p.area_ids, p.type_ids, p.amenity_ids)
            await bus.publish(PREFERENCES_CHANGED, {"tenant_id": uid})
        elif role == "host" and body.host is not None:
            data = body.host.model_dump()
            await repo.HostPrefsRepo(db).upsert({"host_id": uid, **data}, "host_id")
        else:
            raise Unprocessable("preferences.wrong_role", "Send the preferences for your own role")
    except Exception as exc:
        raise map_db_error(exc) from exc
    return await get_preferences(db, user)


async def list_blocks(db: SupabaseHandler, user_id: UUID) -> list[BlockedUser]:
    return [BlockedUser.model_validate(r) for r in await repo.list_blocks(db, user_id)]


async def block_user(db: SupabaseHandler, user_id: UUID, target: UUID) -> None:
    if target == user_id:
        raise Unprocessable("block.self", "You cannot block yourself")
    if not await repo.user_exists(db, target):
        raise NotFound("user.not_found", "User not found")
    await repo.add_block(db, user_id, target)


async def unblock_user(db: SupabaseHandler, user_id: UUID, target: UUID) -> None:
    await repo.remove_block(db, user_id, target)


async def get_person(db: SupabaseHandler, viewer: dict[str, Any], target: UUID) -> PersonProfile:
    row = await repo.person_row(db, target)
    if row is None:
        raise NotFound("user.not_found", "User not found")
    if target != viewer["id"] and await repo.is_blocked_either_way(db, viewer["id"], target):
        raise NotFound("user.not_found", "User not found")
    tier: Tier = await tier_for(db, viewer, target, row["role"])
    return PersonProfile.model_validate(redact("person", row, viewer, tier))


async def get_dashboard(db: SupabaseHandler, user: dict[str, Any]) -> DashboardResponse:
    uid, role = user["id"], user["role"]
    if role == "host":
        counts = await repo.host_counts(db, uid)
    elif role == "tenant":
        counts = await repo.tenant_counts(db, uid)
    else:
        counts = {}
    inquiries = await repo.latest_inquiries(db, uid) if role in ("tenant", "host") else []
    recs = await repo.top_recommendations(db, uid) if role == "tenant" else []
    return DashboardResponse.model_validate(
        {
            "role": role,
            "counts": counts,
            "recent_inquiries": inquiries,
            "top_recommendations": recs,
        }
    )
