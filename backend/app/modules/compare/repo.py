"""SQL for the comparator: provider rows and saved comparison sets."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.supabase_handler.handler import SupabaseHandler

LISTING_COMPARE_SELECT = (
    "v.listing_id, v.title, v.monthly_rent::float as monthly_rent, "
    "v.security_deposit::float as security_deposit, v.service_charge::float as service_charge, "
    "v.size_sqft, v.rent_per_sqft::float as rent_per_sqft, v.bedrooms, v.bathrooms, "
    "v.balconies, v.floor_number, v.furnishing::text as furnishing, v.area_name, "
    "v.property_type, v.host_rating::float as host_rating, "
    "v.verification_status::text as verification_status, v.days_on_market, "
    "v.utilities_included, v.pets_allowed, v.family_allowed, v.bachelor_allowed, "
    "(select count(*)::int from property_amenities pa where pa.property_id = v.property_id) "
    "as amenity_count, "
    "(select pm.storage_path from property_media pm where pm.property_id = v.property_id "
    "order by pm.is_cover desc, pm.sort_order limit 1) as cover_path"
)


async def host_rows(db: SupabaseHandler, ids: list[UUID], viewer_id: UUID) -> list[dict[str, Any]]:
    return await db.fetch(
        """
        select pp.id, pp.role, pp.name, pp.avatar_url, pp.bio, pp.is_verified,
               pp.rating::float as rating, pp.rating_count,
               (select count(*)::int from v_available_listings v where v.host_id = pp.id)
                 as active_listings
        from v_public_profiles pp
        where pp.id = any($1::uuid[]) and pp.role = 'host'
          and not exists (select 1 from user_blocks b
                          where (b.blocker_id = $2 and b.blocked_id = pp.id)
                             or (b.blocker_id = pp.id and b.blocked_id = $2))
        """,
        ids,
        viewer_id,
    )


async def tenant_rows(
    db: SupabaseHandler, ids: list[UUID], viewer_id: UUID
) -> list[dict[str, Any]]:
    return await db.fetch(
        """
        select pp.id, pp.role, pp.name, pp.avatar_url, pp.bio, pp.is_verified,
               pp.rating::float as rating, pp.rating_count,
               t.occupation::text as occupation, t.household_type::text as household_type,
               t.has_pets, t.has_children, t.smokes, t.gender::text as gender,
               t.household_size, u.phone
        from v_public_profiles pp
        join users u on u.id = pp.id
        join tenants t on t.user_id = pp.id
        where pp.id = any($1::uuid[])
          and not exists (select 1 from user_blocks b
                          where (b.blocker_id = $2 and b.blocked_id = pp.id)
                             or (b.blocker_id = pp.id and b.blocked_id = $2))
        """,
        ids,
        viewer_id,
    )


async def list_sets(db: SupabaseHandler, user_id: UUID) -> list[dict[str, Any]]:
    return await db.fetch(
        """
        select s.comparison_id, s.name, s.created_at,
               coalesce(array_agg(coalesce(i.listing_id, i.user_id) order by i.item_id)
                        filter (where i.item_id is not null), '{}') as ids,
               case when bool_or(i.listing_id is not null) then 'listing'
                    else coalesce(max(u.role::text), 'host') end as kind
        from comparison_sets s
        left join comparison_items i on i.comparison_id = s.comparison_id
        left join users u on u.id = i.user_id
        where s.user_id = $1
        group by s.comparison_id order by s.created_at desc
        """,
        user_id,
    )


async def create_set(
    db: SupabaseHandler, user_id: UUID, name: str | None, kind: str, ids: list[UUID]
) -> UUID:
    async with db.tx(user_id) as conn:
        set_id = await conn.fetchval(
            "insert into comparison_sets (user_id, name) values ($1, $2) returning comparison_id",
            user_id,
            name,
        )
        column = "listing_id" if kind == "listing" else "user_id"
        for target in ids:
            await conn.execute(
                f"insert into comparison_items (comparison_id, {column}) values ($1, $2)",
                set_id,
                target,
            )
    return set_id


async def delete_set(db: SupabaseHandler, user_id: UUID, set_id: UUID) -> None:
    await db.execute(
        "delete from comparison_sets where comparison_id = $1 and user_id = $2", set_id, user_id
    )
