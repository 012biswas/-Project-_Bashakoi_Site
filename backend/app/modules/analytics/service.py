"""Rental analysis over live data and the daily area snapshots (no ML)."""

from __future__ import annotations

from app.core.errors import NotFound
from app.modules.analytics import repo
from app.modules.analytics.schemas import (
    AreaDetail,
    AreaPoint,
    AreaStat,
    CitySummary,
    PriceBand,
)
from app.supabase_handler.handler import SupabaseHandler


async def summary(db: SupabaseHandler) -> CitySummary:
    return CitySummary.model_validate(await repo.city_summary(db))


async def ranked_areas(
    db: SupabaseHandler, metric: str, descending: bool, limit: int
) -> list[AreaStat]:
    rows = await repo.latest_area_stats(db, metric, descending)
    return [AreaStat.model_validate(r) for r in rows[:limit]]


def _label(lo: int, hi: int | None) -> str:
    return f"৳{lo:,}+" if hi is None else f"৳{lo:,}–{hi:,}"


async def area_detail(db: SupabaseHandler, area_id: int, days: int) -> AreaDetail:
    if not await repo.area_exists(db, area_id):
        raise NotFound("area.not_found", "Area not found")
    stat = await repo.area_stat(db, area_id)
    counts = await repo.band_counts(db, area_id)
    bands = [
        PriceBand(label=_label(lo, hi), min_rent=lo, max_rent=hi, count=n)
        for (lo, hi), n in zip(repo.BANDS, counts, strict=True)
    ]
    return AreaDetail(
        stat=AreaStat.model_validate({**stat, "rank": None}) if stat else None,
        history=[AreaPoint.model_validate(r) for r in await repo.area_history(db, area_id, days)],
        price_bands=bands,
    )


async def ensure_snapshots(db: SupabaseHandler) -> None:
    """Fill the snapshot table once at startup when nothing has run yet."""
    if await repo.snapshot_count(db) == 0:
        await repo.refresh_area_stats(db)
