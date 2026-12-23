"""SQL for users: profile, settings, preferences, blocks, public profile, dashboard counts."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.supabase_handler.handler import SupabaseHandler
from app.supabase_handler.repo import Repo


class UsersRepo(Repo):
    table = "users"
    pk = "id"
    columns = frozenset({"full_name", "display_name", "phone", "avatar_url", "bio"})


class TenantsRepo(Repo):
    table = "tenants"
    pk = "user_id"
    columns = frozenset(
        {
            "gender",
            "occupation",
            "household_type",
            "household_size",
            "has_children",
            "has_pets",
            "smokes",
        }
    )


class HostsRepo(Repo):
    table = "hosts"
    pk = "user_id"
    columns = frozenset({"provider_type"})


class SettingsRepo(Repo):
    table = "user_settings"
    pk = "user_id"
    columns = frozenset({"theme", "language", "email_notifications", "push_notifications"})


class TenantPrefsRepo(Repo):
    table = "tenant_preferences"
    pk = "tenant_id"
    columns = frozenset(
        {
            "tenant_id",
            "budget_min",
            "budget_max",
            "min_bedrooms",
            "min_bathrooms",
            "min_size_sqft",
            "max_size_sqft",
            "furnishing",
            "requires_rent_freeze",
            "min_host_reputation",
        }
    )


class HostPrefsRepo(Repo):
    table = "host_tenant_preferences"
    pk = "host_id"
    columns = frozenset(
        {
            "host_id",
            "gender_policy",
            "family_allowed",
            "bachelor_allowed",
            "couples_allowed",
            "students_allowed",
            "professionals_allowed",
            "pets_allowed",
            "children_allowed",
            "smoking_allowed",
            "rent_freeze_allowed",
            "min_tenant_reputation",
        }
    )


async def get_profile_row(db: SupabaseHandler, user_id: UUID) -> dict[str, Any] | None:
    return await db.fetchrow(
        """
        select u.id, u.role, u.full_name, u.display_name, u.phone, u.bio, u.avatar_url,
               t.gender, t.occupation, t.household_type, t.household_size,
               t.has_children, t.has_pets, t.smokes,
               h.provider_type, h.verification_status
        from users u
        left join tenants t on t.user_id = u.id
        left join hosts h on h.user_id = u.id
        where u.id = $1
        """,
        user_id,
    )


async def tenant_pref_links(db: SupabaseHandler, tenant_id: UUID) -> dict[str, list[int]]:
    rows = await db.fetchrow(
        """
        select
          coalesce((select array_agg(area_id order by area_id)
                    from tenant_preferred_areas where tenant_id = $1), '{}') as area_ids,
          coalesce((select array_agg(type_id order by type_id)
                    from tenant_preferred_property_types where tenant_id = $1), '{}') as type_ids,
          coalesce((select array_agg(amenity_id order by amenity_id)
                    from tenant_preferred_amenities where tenant_id = $1), '{}') as amenity_ids
        """,
        tenant_id,
    )
    return {k: list(v) for k, v in (rows or {}).items()}


async def replace_tenant_links(
    conn: Any, tenant_id: UUID, area_ids: list[int], type_ids: list[int], amenity_ids: list[int]
) -> None:
    for table, col, ids, cast in (
        ("tenant_preferred_areas", "area_id", area_ids, "int[]"),
        ("tenant_preferred_property_types", "type_id", type_ids, "smallint[]"),
        ("tenant_preferred_amenities", "amenity_id", amenity_ids, "smallint[]"),
    ):
        await conn.execute(f"delete from {table} where tenant_id = $1", tenant_id)
        if ids:
            await conn.execute(
                f"insert into {table} (tenant_id, {col}) "
                f"select $1, x from unnest($2::{cast}) as x on conflict do nothing",
                tenant_id,
                ids,
            )


async def list_blocks(db: SupabaseHandler, user_id: UUID) -> list[dict[str, Any]]:
    return await db.fetch(
        """
        select b.blocked_id as user_id, coalesce(u.display_name, u.full_name) as name,
               b.created_at
        from user_blocks b join users u on u.id = b.blocked_id
        where b.blocker_id = $1 order by b.created_at desc
        """,
        user_id,
    )


async def user_exists(db: SupabaseHandler, user_id: UUID) -> bool:
    return bool(await db.fetchval("select exists(select 1 from users where id = $1)", user_id))


async def add_block(db: SupabaseHandler, blocker: UUID, blocked: UUID) -> None:
    await db.execute(
        "insert into user_blocks (blocker_id, blocked_id) values ($1, $2) on conflict do nothing",
        blocker,
        blocked,
    )


async def remove_block(db: SupabaseHandler, blocker: UUID, blocked: UUID) -> None:
    await db.execute(
        "delete from user_blocks where blocker_id = $1 and blocked_id = $2", blocker, blocked
    )


async def is_blocked_either_way(db: SupabaseHandler, a: UUID, b: UUID) -> bool:
    return bool(
        await db.fetchval(
            """
            select exists(select 1 from user_blocks
                          where (blocker_id = $1 and blocked_id = $2)
                             or (blocker_id = $2 and blocked_id = $1))
            """,
            a,
            b,
        )
    )


async def person_row(db: SupabaseHandler, user_id: UUID) -> dict[str, Any] | None:
    return await db.fetchrow(
        """
        select pp.id, pp.role, pp.name, pp.avatar_url, pp.bio, pp.is_verified,
               pp.rating, pp.rating_count,
               t.occupation, t.household_type, t.has_pets, t.has_children, t.smokes,
               t.gender, t.household_size, u.phone
        from v_public_profiles pp
        join users u on u.id = pp.id
        left join tenants t on t.user_id = pp.id
        where pp.id = $1
        """,
        user_id,
    )


async def tenant_counts(db: SupabaseHandler, user_id: UUID) -> dict[str, int]:
    row = await db.fetchrow(
        """
        select
          (select count(*) from favorite_listings where tenant_id = $1)::int as favorites,
          (select count(*) from saved_searches where tenant_id = $1)::int as saved_searches,
          (select count(*) from inquiries where tenant_id = $1 and status = 'pending')::int
             as pending_inquiries,
          (select count(*) from bookings where tenant_id = $1
             and status in ('held','confirmed'))::int as active_bookings,
          (select count(*) from notifications where user_id = $1 and not is_read)::int
             as unread_notifications
        """,
        user_id,
    )
    return dict(row or {})


async def host_counts(db: SupabaseHandler, user_id: UUID) -> dict[str, int]:
    row = await db.fetchrow(
        """
        select
          (select count(*) from listings l join properties p using (property_id)
             where p.host_id = $1 and l.deleted_at is null)::int as listings,
          (select count(*) from available_listings al
             join listings l using (listing_id) join properties p using (property_id)
             where p.host_id = $1 and l.deleted_at is null)::int as available_listings,
          (select count(*) from inquiries i join listings l using (listing_id)
             join properties p using (property_id)
             where p.host_id = $1 and i.status = 'pending')::int as pending_inquiries,
          (select count(*) from bookings b join listings l using (listing_id)
             join properties p using (property_id)
             where p.host_id = $1 and b.status in ('held','confirmed'))::int as active_bookings,
          (select count(*) from notifications where user_id = $1 and not is_read)::int
             as unread_notifications
        """,
        user_id,
    )
    return dict(row or {})


async def latest_inquiries(
    db: SupabaseHandler, user_id: UUID, limit: int = 5
) -> list[dict[str, Any]]:
    return await db.fetch(
        """
        select i.inquiry_id, i.listing_id, l.title as listing_title, i.status, i.created_at
        from inquiries i
        join listings l on l.listing_id = i.listing_id
        join properties p on p.property_id = l.property_id
        where i.tenant_id = $1 or p.host_id = $1
        order by i.created_at desc limit $2
        """,
        user_id,
        limit,
    )


async def top_recommendations(
    db: SupabaseHandler, tenant_id: UUID, limit: int = 5
) -> list[dict[str, Any]]:
    return await db.fetch(
        """
        select v.listing_id, v.title, v.monthly_rent, v.area_name, r.score as match_pct
        from recommendations r
        join v_available_listings v on v.listing_id = r.listing_id
        where r.tenant_id = $1
        order by r.score desc limit $2
        """,
        tenant_id,
        limit,
    )
