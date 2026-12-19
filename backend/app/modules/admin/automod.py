"""Automatic moderation ladder (NFR-04). Removal is only PROPOSED for a human to confirm."""

from __future__ import annotations

from typing import Any

from app.core import deps
from app.core.notifications import notify
from app.modules.admin.audit import write_audit
from app.supabase_handler.handler import SupabaseHandler

MIN_RATINGS = 5
LOW_AVG = 2.0
ESCALATE_AFTER_DAYS = 30

_LOW_RATED = """
select u.id, u.account_status::text as status
from users u join user_reputation ur on ur.user_id = u.id
where u.role in ('tenant', 'host') and ur.rating_count >= $1 and ur.weighted_avg < $2
"""


async def _record(db: SupabaseHandler, user_id: Any, action: str, status: str, reason: str) -> None:
    async with db.tx() as conn:
        action_id = await conn.fetchval(
            "insert into moderation_actions (action_type, target_user_id, admin_id, reason) "
            "values ($1::moderation_action_type, $2, null, $3) returning action_id",
            action, user_id, reason,
        )  # fmt: skip
        await conn.execute(
            "update users set account_status = $2::account_status where id = $1", user_id, status
        )
    await write_audit(db, None, f"automod.{action}", "moderation_action", action_id)
    await notify(db, user_id, "moderation", f"Account {action}", reason)


async def propose_removal(db: SupabaseHandler, user_id: Any) -> bool:
    """Create an escalated report (reporter = first admin) unless one is already open."""
    exists = await db.fetchval(
        "select exists(select 1 from reports where target_user_id = $1 "
        "and status in ('open', 'under_review', 'escalated') and description like 'Automatic:%')",
        user_id,
    )
    admin_id = await db.fetchval(
        "select id from users where role = 'admin' order by created_at limit 1"
    )
    if exists or admin_id is None:
        return False
    await db.execute(
        "insert into reports (reporter_id, target_user_id, report_type, description, status) "
        "values ($1, $2, 'other', $3, 'escalated')",
        admin_id, user_id,
        "Automatic: persistently low ratings after warning and suspension. Removal proposed.",
    )  # fmt: skip
    return True


async def auto_moderate(db: SupabaseHandler) -> dict[str, int]:
    """warn -> suspend (30 days later) -> propose removal (30 days later). Never removes."""
    counts = {"warned": 0, "suspended": 0, "proposed": 0}
    for row in await db.fetch(_LOW_RATED, MIN_RATINGS, LOW_AVG):
        uid, status = row["id"], row["status"]
        last = await db.fetchrow(
            "select action_type::text as t, created_at, "
            "created_at < now() - make_interval(days => $2) as old "
            "from moderation_actions where target_user_id = $1 and admin_id is null "
            "order by created_at desc limit 1",
            uid, ESCALATE_AFTER_DAYS,
        )  # fmt: skip
        if status == "active" and last is None:
            await _record(db, uid, "warning", "warned", "Ratings stayed below 2.0 (automatic).")
            counts["warned"] += 1
        elif status == "warned" and last and last["t"] == "warning" and last["old"]:
            await _record(db, uid, "suspension", "suspended", "Ratings still low (automatic).")
            counts["suspended"] += 1
        elif status == "suspended" and last and last["t"] == "suspension" and last["old"]:
            counts["proposed"] += int(await propose_removal(db, uid))
    if counts["warned"] or counts["suspended"]:
        deps.clear_user_cache()
    return counts


async def lift_expired_suspensions(db: SupabaseHandler) -> int:
    """Restore accounts whose manual suspension ran out (latest action is an expired one)."""
    rows = await db.fetch(
        """
        select u.id from users u
        where u.account_status = 'suspended'
          and (select a.action_type::text = 'suspension' and a.expires_at is not null
                      and a.expires_at < now()
               from moderation_actions a where a.target_user_id = u.id
               order by a.created_at desc limit 1)
        """
    )
    for r in rows:
        await db.execute("update users set account_status = 'active' where id = $1", r["id"])
    if rows:
        deps.clear_user_cache()
    return len(rows)
