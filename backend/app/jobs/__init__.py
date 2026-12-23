"""Background jobs (APScheduler). One line per job in ``JOBS``; ML jobs are added later."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from typing import Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import settings
from app.modules.admin import automod
from app.modules.analytics import repo as analytics_repo
from app.modules.browse.engagement import notify_saved_searches
from app.modules.browse.repo import recently_published
from app.modules.listings import repo as listings_repo
from app.modules.transactions import service as transactions
from app.recommend.service import refresh_all_tenants
from app.supabase_handler.handler import SupabaseHandler, get_db_handler

log = logging.getLogger("bashakoi.jobs")
Job = Callable[[SupabaseHandler], Awaitable[Any]]


def cron(expr: str) -> CronTrigger:
    return CronTrigger.from_crontab(expr)


def every(**kw: int) -> IntervalTrigger:
    return IntervalTrigger(**kw)


async def purge_chat(db: SupabaseHandler) -> None:
    await db.execute("select purge_expired_chat_messages()")


async def saved_search_sweep(db: SupabaseHandler) -> None:
    for listing_id in await recently_published(db):
        await notify_saved_searches(db, listing_id)


async def compute_bounce_scores(db: SupabaseHandler) -> None:
    if settings.feature_bounce_score:
        await analytics_repo.compute_bounce_scores(db)


# (callable, trigger, only_without_pg_cron)
JOBS: list[tuple[Job, Any, bool]] = [
    (listings_repo.expire_stale, cron("0 2 * * *"), False),
    (transactions.expire_bookings, every(minutes=10), False),
    (transactions.mark_settled_tenancies, cron("0 4 * * *"), False),
    (analytics_repo.refresh_listing_metrics, every(minutes=30), True),
    (analytics_repo.refresh_area_stats, cron("30 3 * * *"), True),
    (purge_chat, cron("0 3 * * *"), True),
    (compute_bounce_scores, every(hours=1), False),
    (refresh_all_tenants, cron("0 5 * * *"), False),
    (automod.auto_moderate, cron("0 6 * * *"), False),
    (automod.lift_expired_suspensions, every(hours=1), False),
    (saved_search_sweep, every(hours=1), False),
]

_scheduler: AsyncIOScheduler | None = None


def _wrap(job: Job) -> Callable[[], Awaitable[None]]:
    async def run() -> None:
        try:
            await job(get_db_handler())
        except Exception:
            log.exception("job %s failed", getattr(job, "__name__", job))

    return run


def start_scheduler() -> None:
    global _scheduler
    if _scheduler is not None or get_db_handler().pool is None:
        return  # no database (tests, health-only runs): nothing to schedule
    _scheduler = AsyncIOScheduler()
    for job, trigger, db_side in JOBS:
        if db_side and settings.use_pg_cron:
            continue
        _scheduler.add_job(_wrap(job), trigger, name=getattr(job, "__name__", "job"))
    _scheduler.start()


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
