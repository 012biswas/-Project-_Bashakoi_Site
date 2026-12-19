"""Browse: search, listing detail, view events and host directory."""

from __future__ import annotations

import asyncio
from typing import Any
from uuid import UUID

from app.core.errors import NotFound
from app.modules.browse import repo
from app.modules.browse.filters import CARD_SELECT, COUNT_SELECT, ListingFilter, listing_query
from app.modules.browse.schemas import (
    EventCreate,
    HostDetail,
    HostPage,
    HostSummary,
    ListingCard,
    ListingDetail,
    ListingPage,
)
from app.modules.listings.service import signed_url
from app.modules.users.service import get_person
from app.supabase_handler.handler import SupabaseHandler

BOUNCE_SECONDS = 5


async def cards_from_rows(db: SupabaseHandler, rows: list[dict[str, Any]]) -> list[ListingCard]:
    """Turn card rows into DTOs, signing cover photo URLs concurrently."""
    urls = await asyncio.gather(*(signed_url(db, r.get("cover_path")) for r in rows))
    out = []
    for row, url in zip(rows, urls, strict=True):
        data = {k: v for k, v in row.items() if k not in ("cover_path", "property_id")}
        out.append(ListingCard.model_validate({**data, "cover_url": url}))
    return out


async def search_cards(
    db: SupabaseHandler, f: ListingFilter, viewer: dict[str, Any] | None
) -> tuple[list[ListingCard], int]:
    """The single search path: browse, favorites, map popups and compare all come through here."""
    sql, params = listing_query(f, viewer, COUNT_SELECT, order=False, paginate=False)
    total = await db.fetchval(sql, *params) or 0
    sql, params = listing_query(f, viewer, CARD_SELECT)
    return await cards_from_rows(db, await db.fetch(sql, *params)), total


async def search_listings(
    db: SupabaseHandler, f: ListingFilter, viewer: dict[str, Any]
) -> ListingPage:
    items, total = await search_cards(db, f, viewer)
    return ListingPage(items=items, total=total, page=f.page, page_size=f.page_size)


async def get_listing_detail(
    db: SupabaseHandler, viewer: dict[str, Any], listing_id: UUID
) -> ListingDetail:
    row = await repo.detail_row(db, listing_id, viewer["id"])
    if row is None:
        raise NotFound("listing.not_found", "Listing not found")
    prop_id, host_id = row.pop("property_id"), row.get("host_id")
    media_rows = await _media(db, prop_id)
    host = await repo.host_brief(db, host_id) if host_id else None
    breakdown = None
    if viewer["role"] == "tenant":
        breakdown = await repo.match_breakdown(db, viewer["id"], listing_id)
    match = await db.fetchval(
        "select score::float from recommendations "
        "where tenant_id = $1 and listing_id = $2 and model_id is null",
        viewer["id"],
        listing_id,
    )
    detail = ListingDetail.model_validate(
        {
            **row,
            "host": host,
            "host_name": host["name"] if host else None,
            "host_rating": host["rating"] if host else None,
            "restrictions": await repo.restrictions_row(db, listing_id),
            "amenities": await repo.amenity_codes(db, prop_id),
            "landmarks": await repo.nearby_landmarks(db, prop_id),
            "media": media_rows,
            "cover_url": media_rows[0] if media_rows else None,
            "match_pct": match,
            "breakdown": breakdown,
        }
    )
    await repo.record_event(db, listing_id, viewer["id"], "view")
    return detail


async def _media(db: SupabaseHandler, property_id: UUID) -> list[str]:
    from app.modules.listings.repo import media_rows

    rows = await media_rows(db, property_id)
    urls = await asyncio.gather(*(signed_url(db, r["storage_path"]) for r in rows))
    return [u for u in urls if u]


async def record_listing_event(
    db: SupabaseHandler, viewer: dict[str, Any], listing_id: UUID, body: EventCreate
) -> None:
    """Clients report what happened; the server decides whether it counts as a bounce."""
    if body.type != "dwell":
        await repo.record_event(db, listing_id, viewer["id"], body.type, session_id=body.session_id)
        return
    seconds = body.dwell_seconds or 0
    if seconds < BOUNCE_SECONDS:
        await repo.record_event(db, listing_id, viewer["id"], "bounce", seconds, body.session_id)
    else:
        await repo.set_last_view_dwell(db, listing_id, viewer["id"], seconds)


async def list_hosts(
    db: SupabaseHandler,
    viewer: dict[str, Any],
    q: str | None,
    min_rating: float | None,
    verified_only: bool,
    page: int,
    page_size: int,
) -> HostPage:
    rows, total = await repo.list_hosts(
        db, viewer["id"], q, min_rating, verified_only, page_size, (page - 1) * page_size
    )
    return HostPage(
        items=[HostSummary.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


async def get_host_detail(db: SupabaseHandler, viewer: dict[str, Any], host_id: UUID) -> HostDetail:
    profile = await get_person(db, viewer, host_id)
    if profile.role != "host":
        raise NotFound("host.not_found", "Host not found")
    cards, _ = await search_cards(
        db, ListingFilter(host_id=host_id, compatible_only=False, page_size=20), viewer
    )
    return HostDetail(profile=profile, listings=cards)
