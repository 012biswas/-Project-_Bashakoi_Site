"""SQL for the admin console. Read-heavy tables are paged with the shared Sql helper."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.sqlbuilder import Sql
from app.supabase_handler.handler import SupabaseHandler


async def overview(db: SupabaseHandler) -> dict[str, Any]:
    by_role = await db.fetch("select role::text as k, count(*)::int as n from users group by 1")
    by_status = await db.fetch(
        "select account_status::text as k, count(*)::int as n from users group by 1"
    )
    row = await db.fetchrow(
        """
        select (select count(*)::int from v_available_listings) as active_listings,
               (select count(*)::int from reports
                 where status in ('open', 'under_review', 'escalated')) as open_reports,
               (select count(*)::int from verification_requests
                 where status = 'pending') as pending_verifications,
               (select count(*)::int from bookings
                 where status in ('held', 'confirmed')) as active_bookings,
               (select count(*)::int from tenancies where status = 'active') as active_tenancies,
               (select count(*)::int from inquiries
                 where created_at > now() - interval '7 days') as inquiries_last_7_days,
               (select count(*)::int from chat_messages
                 where sent_at > now() - interval '7 days') as messages_last_7_days
        """
    )
    return {
        "users_by_role": {r["k"]: r["n"] for r in by_role},
        "users_by_status": {r["k"]: r["n"] for r in by_status},
        **(row or {}),
    }


async def _paged(
    db: SupabaseHandler, sql: Sql, base: str, select: str, order: str, limit: int, offset: int
) -> tuple[list[dict[str, Any]], int]:
    where = sql.where()
    total = await db.fetchval(f"select count(*)::int {base} {where}", *sql.params)
    lim, off = sql.ph(limit), sql.ph(offset)
    rows = await db.fetch(
        f"select {select} {base} {where} order by {order} limit {lim} offset {off}", *sql.params
    )
    return rows, total


async def users(
    db: SupabaseHandler,
    role: str | None,
    status: str | None,
    q: str | None,
    limit: int,
    offset: int,
) -> tuple[list[dict[str, Any]], int]:
    sql = Sql()
    if role:
        sql.add("u.role = {}::user_role", role)
    if status:
        sql.add("u.account_status = {}::account_status", status)
    if q:
        sql.add("(u.full_name ILIKE {} OR au.email ILIKE {})", f"%{q}%", f"%{q}%")
    base = (
        "from users u left join auth.users au on au.id = u.id "
        "left join user_reputation ur on ur.user_id = u.id "
        "left join hosts h on h.user_id = u.id"
    )
    select = (
        "u.id, u.role::text as role, u.full_name, au.email, "
        "u.account_status::text as account_status, "
        "u.created_at, ur.weighted_avg::float as rating, ur.rating_count, "
        "h.verification_status::text as verification_status"
    )
    return await _paged(db, sql, base, select, "u.created_at desc", limit, offset)


async def interactions(
    db: SupabaseHandler, status: str | None, limit: int, offset: int
) -> tuple[list[dict[str, Any]], int]:
    sql = Sql()
    if status:
        sql.add("i.status = {}::inquiry_status", status)
    base = (
        "from inquiries i join listings l on l.listing_id = i.listing_id "
        "join properties p on p.property_id = l.property_id "
        "join users tu on tu.id = i.tenant_id left join users hu on hu.id = p.host_id "
        "left join chat_conversations c on c.tenant_id = i.tenant_id "
        "and c.host_id = p.host_id and c.listing_id = i.listing_id"
    )
    select = (
        "i.inquiry_id, i.listing_id, l.title as listing_title, i.tenant_id, "
        "coalesce(tu.display_name, tu.full_name) as tenant_name, p.host_id, "
        "coalesce(hu.display_name, hu.full_name) as host_name, i.status::text as status, "
        "coalesce(c.message_count, 0) as message_count, i.created_at"
    )
    return await _paged(db, sql, base, select, "i.created_at desc", limit, offset)


async def transactions(
    db: SupabaseHandler, kind: str | None, limit: int, offset: int
) -> tuple[list[dict[str, Any]], int]:
    union = """
        select 'booking' as kind, b.booking_id as id, b.listing_id, l.title as listing_title,
               b.tenant_id, coalesce(u.display_name, u.full_name) as tenant_name,
               b.status::text as status, null::float as amount, b.created_at
        from bookings b join listings l using (listing_id) join users u on u.id = b.tenant_id
        union all
        select 'tenancy', t.tenancy_id, t.listing_id, l.title, t.tenant_id,
               coalesce(u.display_name, u.full_name), t.status::text,
               t.agreed_monthly_rent::float, t.created_at
        from tenancies t join listings l using (listing_id) join users u on u.id = t.tenant_id
    """
    sql = Sql()
    if kind:
        sql.add("kind = {}", kind)
    base = f"from ({union}) x"
    return await _paged(db, sql, base, "*", "created_at desc", limit, offset)


async def reports(
    db: SupabaseHandler,
    status: str | None,
    limit: int,
    offset: int,
    report_id: UUID | None = None,
) -> tuple[list[dict[str, Any]], int]:
    sql = Sql()
    if report_id:
        sql.add("r.report_id = {}", report_id)
    if status:
        sql.add("r.status = {}::report_status", status)
    base = (
        "from reports r join users ru on ru.id = r.reporter_id "
        "left join listings tl on tl.listing_id = r.target_listing_id "
        "left join users tu on tu.id = r.target_user_id"
    )
    select = (
        "r.report_id, r.reporter_id, coalesce(ru.display_name, ru.full_name) as reporter_name, "
        "r.target_listing_id, tl.title as target_listing_title, r.target_user_id, "
        "coalesce(tu.display_name, tu.full_name) as target_user_name, "
        "r.report_type::text as report_type, r.description, r.status::text as status, "
        "r.assigned_admin_id, r.resolution_note, r.created_at, r.resolved_at"
    )
    return await _paged(db, sql, base, select, "r.created_at desc", limit, offset)


async def get_report(db: SupabaseHandler, report_id: UUID) -> dict[str, Any] | None:
    rows, _ = await reports(db, None, 1, 0, report_id)
    return rows[0] if rows else None


async def update_report(
    db: SupabaseHandler,
    report_id: UUID,
    status: str | None,
    admin_id: UUID | None,
    note: str | None,
) -> None:
    await db.execute(
        """
        update reports set
          status = coalesce($2::report_status, status),
          assigned_admin_id = coalesce($3, assigned_admin_id),
          resolution_note = coalesce($4, resolution_note),
          resolved_at = case when $2 in ('resolved', 'dismissed') then now() else resolved_at end
        where report_id = $1
        """,
        report_id,
        status,
        admin_id,
        note,
    )


async def audit_log(
    db: SupabaseHandler, entity_type: str | None, actor_id: UUID | None, limit: int, offset: int
) -> tuple[list[dict[str, Any]], int]:
    sql = Sql()
    if entity_type:
        sql.add("a.entity_type = {}", entity_type)
    if actor_id:
        sql.add("a.actor_id = {}", actor_id)
    base = "from audit_log a left join users u on u.id = a.actor_id"
    select = (
        "a.log_id, a.actor_id, coalesce(u.display_name, u.full_name) as actor_name, a.action, "
        "a.entity_type, a.entity_id, a.details, a.created_at"
    )
    return await _paged(db, sql, base, select, "a.created_at desc, a.log_id desc", limit, offset)


async def user_brief(db: SupabaseHandler, user_id: UUID) -> dict[str, Any] | None:
    return await db.fetchrow(
        "select id, role::text as role, account_status::text as account_status from users "
        "where id = $1",
        user_id,
    )


async def listing_exists(db: SupabaseHandler, listing_id: UUID) -> bool:
    return bool(
        await db.fetchval("select exists(select 1 from listings where listing_id=$1)", listing_id)
    )


async def apply_user_status(conn: Any, user_id: UUID, status: str) -> None:
    await conn.execute(
        "update users set account_status = $2::account_status where id = $1", user_id, status
    )


async def set_listing_deleted(conn: Any, listing_id: UUID, deleted: bool) -> None:
    await conn.execute(
        "update listings set deleted_at = case when $2 then now() else null end "
        "where listing_id = $1",
        listing_id,
        deleted,
    )


async def insert_action(
    conn: Any,
    action_type: str,
    user_id: UUID | None,
    listing_id: UUID | None,
    admin_id: UUID | None,
    report_id: UUID | None,
    reason: str,
    expires_at: Any,
) -> UUID:
    return await conn.fetchval(
        """
        insert into moderation_actions (action_type, target_user_id, target_listing_id, admin_id,
                                        report_id, reason, expires_at)
        values ($1::moderation_action_type, $2, $3, $4, $5, $6, $7) returning action_id
        """,
        action_type,
        user_id,
        listing_id,
        admin_id,
        report_id,
        reason,
        expires_at,
    )


async def resolve_report(conn: Any, report_id: UUID) -> None:
    await conn.execute(
        "update reports set status = 'resolved', resolved_at = now() where report_id = $1 "
        "and status not in ('resolved', 'dismissed')",
        report_id,
    )


async def set_listing_verification(conn: Any, listing_id: UUID, verified: bool) -> None:
    await conn.execute(
        "update listings set verification_status = $2::verification_status, "
        "last_verified_at = case when $2 = 'verified' then now() else last_verified_at end "
        "where listing_id = $1",
        listing_id,
        "verified" if verified else "unverified",
    )
