"""SQL for ratings: evidence lookup, inserts, listings and reports."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.supabase_handler.handler import SupabaseHandler

# Level order: higher index wins when several unrated pieces of evidence exist.
LEVEL_RANK = {"chat_only": 1, "booked": 2, "handed_over": 3, "settled_tenant": 4}


async def user_role(db: SupabaseHandler, user_id: UUID) -> str | None:
    return await db.fetchval("select role::text from users where id = $1", user_id)


async def unrated_evidence(
    db: SupabaseHandler, rater: UUID, ratee: UUID, listing_id: UUID | None
) -> list[dict[str, Any]]:
    """Every interaction between the pair that this rater has not rated yet."""
    return await db.fetch(
        """
        with pair as (
          select l.listing_id, p.property_id, tenant_id_of.tenant_id
          from listings l join properties p on p.property_id = l.property_id
          cross join lateral (select unnest(array[$1::uuid, $2::uuid]) as tenant_id) tenant_id_of
          where ($3::uuid is null or l.listing_id = $3)
            and ((p.host_id = $2 and tenant_id_of.tenant_id = $1)
              or (p.host_id = $1 and tenant_id_of.tenant_id = $2))
        )
        select 'tenancy' as kind, t.tenancy_id as evidence_id, pr.property_id,
               case when t.settled_at is not null then 'settled_tenant'
                    else 'handed_over' end as level
        from tenancies t join pair pr on pr.listing_id = t.listing_id
                                     and pr.tenant_id = t.tenant_id
        where not exists (select 1 from ratings r where r.rater_id = $1 and r.ratee_id = $2
                          and r.tenancy_id = t.tenancy_id)
        union all
        select 'booking', b.booking_id, pr.property_id, 'booked'
        from bookings b join pair pr on pr.listing_id = b.listing_id
                                    and pr.tenant_id = b.tenant_id
        where b.status in ('confirmed', 'completed')
          and not exists (select 1 from ratings r where r.rater_id = $1 and r.ratee_id = $2
                          and r.booking_id = b.booking_id)
        union all
        select 'conversation', c.conversation_id, p.property_id, 'chat_only'
        from chat_conversations c
        left join listings l on l.listing_id = c.listing_id
        left join properties p on p.property_id = l.property_id
        where c.message_count > 0
          and ((c.tenant_id = $1 and c.host_id = $2) or (c.tenant_id = $2 and c.host_id = $1))
          and ($3::uuid is null or c.listing_id = $3)
          and not exists (select 1 from ratings r where r.rater_id = $1 and r.ratee_id = $2
                          and r.conversation_id = c.conversation_id)
        union all
        select 'inquiry', i.inquiry_id, pr.property_id, 'chat_only'
        from inquiries i join pair pr on pr.listing_id = i.listing_id
                                     and pr.tenant_id = i.tenant_id
        where not exists (select 1 from ratings r where r.rater_id = $1 and r.ratee_id = $2
                          and r.inquiry_id = i.inquiry_id)
        """,
        rater,
        ratee,
        listing_id,
    )


async def has_any_evidence(db: SupabaseHandler, rater: UUID, ratee: UUID) -> bool:
    return bool(
        await db.fetchval(
            """
            select exists(select 1 from chat_conversations c
                          where (c.tenant_id = $1 and c.host_id = $2)
                             or (c.tenant_id = $2 and c.host_id = $1))
                or exists(select 1 from tenancies t join listings l using (listing_id)
                          join properties p using (property_id)
                          where (t.tenant_id = $1 and p.host_id = $2)
                             or (t.tenant_id = $2 and p.host_id = $1))
            """,
            rater,
            ratee,
        )
    )


async def dimension_ids(db: SupabaseHandler, role: str) -> dict[str, int]:
    rows = await db.fetch(
        "select code, dimension_id::int as dimension_id from rating_dimensions "
        "where applies_to = $1::user_role",
        role,
    )
    return {r["code"]: r["dimension_id"] for r in rows}


async def insert_rating(
    conn: Any,
    rater: UUID,
    ratee: UUID,
    property_id: UUID | None,
    overall: int,
    comment: str | None,
    level: str,
    evidence_col: str,
    evidence_id: UUID,
) -> dict[str, Any]:
    row = await conn.fetchrow(
        f"""
        insert into ratings (rater_id, ratee_id, property_id, overall_score, comment,
                             interaction_level, {evidence_col})
        values ($1, $2, $3, $4, $5, $6::interaction_level, $7)
        returning rating_id, interaction_level::text as interaction_level, weight::float as weight
        """,
        rater,
        ratee,
        property_id,
        overall,
        comment,
        level,
        evidence_id,
    )
    return dict(row)


async def insert_scores(conn: Any, rating_id: UUID, scores: dict[int, int]) -> None:
    for dim_id, score in scores.items():
        await conn.execute(
            "insert into rating_scores (rating_id, dimension_id, score) values ($1, $2, $3)",
            rating_id,
            dim_id,
            score,
        )


async def ratings_for(
    db: SupabaseHandler, ratee: UUID, limit: int, offset: int
) -> tuple[list[dict[str, Any]], int, dict[str, Any] | None]:
    total = await db.fetchval("select count(*)::int from ratings where ratee_id = $1", ratee)
    rows = await db.fetch(
        """
        select r.rating_id, r.rater_id, coalesce(u.display_name, u.full_name) as rater_name,
               r.overall_score, r.comment, r.interaction_level::text as interaction_level,
               r.weight::float as weight, r.created_at,
               coalesce((select jsonb_object_agg(d.code, s.score)
                         from rating_scores s join rating_dimensions d using (dimension_id)
                         where s.rating_id = r.rating_id), '{}'::jsonb) as scores
        from ratings r join users u on u.id = r.rater_id
        where r.ratee_id = $1 order by r.created_at desc limit $2 offset $3
        """,
        ratee,
        limit,
        offset,
    )
    rep = await db.fetchrow(
        "select weighted_avg::float as weighted_avg, rating_count from user_reputation "
        "where user_id = $1",
        ratee,
    )
    return rows, total, rep


async def insert_report(
    db: SupabaseHandler, reporter: UUID, data: dict[str, Any]
) -> dict[str, Any]:
    row = await db.fetchrow(
        """
        insert into reports (reporter_id, target_listing_id, target_user_id, report_type,
                             description)
        values ($1, $2, $3, $4::report_type, $5)
        returning report_id, status::text as status
        """,
        reporter,
        data["target_listing_id"],
        data["target_user_id"],
        data["report_type"],
        data["description"],
    )
    return dict(row)


async def listing_exists(db: SupabaseHandler, listing_id: UUID) -> bool:
    return bool(
        await db.fetchval(
            "select exists(select 1 from listings where listing_id = $1 and deleted_at is null)",
            listing_id,
        )
    )


async def user_exists(db: SupabaseHandler, user_id: UUID) -> bool:
    return bool(await db.fetchval("select exists(select 1 from users where id = $1)", user_id))
