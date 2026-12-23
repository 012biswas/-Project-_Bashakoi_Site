"""Tenant engagement: favorites, saved searches (and their matcher), notifications."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from app.core.errors import NotFound, Unprocessable, map_db_error
from app.core.events import LISTING_PUBLISHED, bus
from app.core.notifications import notify
from app.modules.browse import repo
from app.modules.browse.filters import COUNT_SELECT, ListingFilter, listing_query
from app.modules.browse.schemas import (
    ListingPage,
    MarkRead,
    NotificationItem,
    NotificationPage,
    SavedSearch,
    SavedSearchCreate,
    SavedSearchUpdate,
)
from app.modules.browse.service import search_cards
from app.supabase_handler.handler import SupabaseHandler


async def list_favorites(
    db: SupabaseHandler, viewer: dict[str, Any], page: int, page_size: int
) -> ListingPage:
    ids, total = await repo.favorite_ids(db, viewer["id"], page_size, (page - 1) * page_size)
    if not ids:
        return ListingPage(items=[], total=total, page=page, page_size=page_size)
    f = ListingFilter(ids=ids, compatible_only=False, page_size=len(ids))
    cards, _ = await search_cards(db, f, viewer)
    order = {lid: i for i, lid in enumerate(ids)}
    cards.sort(key=lambda c: order.get(c.listing_id, 0))
    return ListingPage(items=cards, total=total, page=page, page_size=page_size)


async def add_favorite(db: SupabaseHandler, viewer: dict[str, Any], listing_id: UUID) -> None:
    exists = await db.fetchval(
        "select exists(select 1 from listings where listing_id = $1 and deleted_at is null)",
        listing_id,
    )
    if not exists:
        raise NotFound("listing.not_found", "Listing not found")
    try:
        added = await repo.add_favorite(db, viewer["id"], listing_id)
    except Exception as exc:
        raise map_db_error(exc) from exc
    if added:
        await repo.record_event(db, listing_id, viewer["id"], "save")


async def remove_favorite(db: SupabaseHandler, viewer: dict[str, Any], listing_id: UUID) -> None:
    if await repo.remove_favorite(db, viewer["id"], listing_id):
        await repo.record_event(db, listing_id, viewer["id"], "unsave")


def _validated_filters(raw: dict[str, Any]) -> dict[str, Any]:
    try:
        return ListingFilter.model_validate(raw).stored()
    except ValueError as exc:
        raise Unprocessable(
            "search.invalid_filters",
            "Those search filters are not valid",
            {"filters": str(exc)[:120]},
        ) from exc


async def list_saved_searches(db: SupabaseHandler, tenant_id: UUID) -> list[SavedSearch]:
    rows = await repo.SavedSearchesRepo(db).list({"tenant_id": tenant_id}, "created_at desc", 100)
    return [SavedSearch.model_validate(r) for r in rows]


async def create_saved_search(
    db: SupabaseHandler, tenant_id: UUID, body: SavedSearchCreate
) -> SavedSearch:
    row = await repo.SavedSearchesRepo(db).insert(
        {
            "tenant_id": tenant_id,
            "name": body.name,
            "filters": _validated_filters(body.filters),
            "notify_on_match": body.notify_on_match,
        }
    )
    return SavedSearch.model_validate(row)


async def update_saved_search(
    db: SupabaseHandler, tenant_id: UUID, search_id: UUID, body: SavedSearchUpdate
) -> SavedSearch:
    searches = repo.SavedSearchesRepo(db)
    current = await searches.get(search_id)
    if current is None or current["tenant_id"] != tenant_id:
        raise NotFound("search.not_found", "Saved search not found")
    data = body.model_dump(exclude_unset=True)
    if data.get("filters") is not None:
        data["filters"] = _validated_filters(data["filters"])
    row = await searches.update(search_id, {k: v for k, v in data.items() if v is not None})
    return SavedSearch.model_validate(row)


async def delete_saved_search(db: SupabaseHandler, tenant_id: UUID, search_id: UUID) -> None:
    await db.execute(
        "delete from saved_searches where search_id = $1 and tenant_id = $2", search_id, tenant_id
    )


async def notifications(
    db: SupabaseHandler, user_id: UUID, unread_only: bool, page: int, page_size: int
) -> NotificationPage:
    rows, total, unread = await repo.notifications_page(
        db, user_id, unread_only, page_size, (page - 1) * page_size
    )
    return NotificationPage(
        items=[NotificationItem.model_validate(r) for r in rows],
        total=total,
        unread=unread,
        page=page,
        page_size=page_size,
    )


async def mark_notifications_read(db: SupabaseHandler, user_id: UUID, body: MarkRead) -> None:
    await repo.mark_read(db, user_id, body.ids)


async def notify_saved_searches(db: SupabaseHandler, listing_id: UUID) -> int:
    """Create a notification for every saved search that matches the listing (deduplicated).

    Reuses ``listing_query`` with ``ids=[listing_id]`` (rule R3): no second matcher.
    """
    sent = 0
    for target in await repo.notify_targets(db):
        tenant = {"id": target["tenant_id"], "role": "tenant"}
        try:
            f = ListingFilter.model_validate({**target["filters"], "ids": [listing_id]})
        except ValueError:
            continue
        sql, params = listing_query(f, tenant, COUNT_SELECT, order=False, paginate=False)
        if not await db.fetchval(sql, *params):
            continue
        if await repo.already_notified(db, target["tenant_id"], target["search_id"], listing_id):
            continue
        await notify(
            db,
            target["tenant_id"],
            "saved_search_match",
            f"New match for “{target['name']}”",
            payload={"listing_id": str(listing_id), "search_id": str(target["search_id"])},
        )
        sent += 1
    return sent


def register_observers(db: SupabaseHandler) -> None:
    async def on_published(payload: dict[str, Any]) -> None:
        await notify_saved_searches(db, payload["listing_id"])

    bus.subscribe(LISTING_PUBLISHED, on_published)
