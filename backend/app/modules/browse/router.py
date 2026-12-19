"""HTTP routes for browse, favorites, saved searches and notifications."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.core.deps import current_user, get_db, pagination_params
from app.core.pagination import PageParams
from app.modules.browse import engagement, service
from app.modules.browse.filters import ListingFilter
from app.modules.browse.schemas import (
    EventCreate,
    HostDetail,
    HostPage,
    ListingDetail,
    ListingPage,
    MarkRead,
    NotificationPage,
    SavedSearch,
    SavedSearchCreate,
    SavedSearchUpdate,
)
from app.modules.privilege.schemas import Cap
from app.modules.privilege.service import require
from app.supabase_handler.handler import SupabaseHandler

router = APIRouter(tags=["browse"])

Db = Annotated[SupabaseHandler, Depends(get_db)]
Browser = Annotated[dict[str, Any], Depends(require(Cap.LISTING_BROWSE))]
Saver = Annotated[dict[str, Any], Depends(require(Cap.LISTING_SAVE))]
Anyone = Annotated[dict[str, Any], Depends(current_user)]
Paging = Annotated[PageParams, Depends(pagination_params)]


@router.get("/browse/listings", response_model=ListingPage, operation_id="browse_search_listings")
async def search_listings(
    filters: Annotated[ListingFilter, Query()], db: Db, user: Browser
) -> ListingPage:
    return await service.search_listings(db, filters, user)


@router.get(
    "/browse/listings/{listing_id}",
    response_model=ListingDetail,
    operation_id="browse_listing_detail",
)
async def listing_detail(listing_id: UUID, db: Db, user: Browser) -> ListingDetail:
    return await service.get_listing_detail(db, user, listing_id)


@router.post(
    "/browse/listings/{listing_id}/events", status_code=204, operation_id="browse_log_event"
)
async def log_event(listing_id: UUID, body: EventCreate, db: Db, user: Browser) -> None:
    await service.record_listing_event(db, user, listing_id, body)


@router.get("/browse/hosts", response_model=HostPage, operation_id="browse_list_hosts")
async def list_hosts(
    db: Db,
    user: Browser,
    page: Paging,
    q: str | None = None,
    min_rating: Annotated[float | None, Query(ge=1, le=5)] = None,
    verified_only: bool = False,
) -> HostPage:
    return await service.list_hosts(
        db, user, q, min_rating, verified_only, page.page, page.page_size
    )


@router.get("/browse/hosts/{host_id}", response_model=HostDetail, operation_id="browse_host_detail")
async def host_detail(host_id: UUID, db: Db, user: Browser) -> HostDetail:
    return await service.get_host_detail(db, user, host_id)


@router.get("/me/favorites", response_model=ListingPage, operation_id="browse_list_favorites")
async def list_favorites(db: Db, user: Saver, page: Paging) -> ListingPage:
    return await engagement.list_favorites(db, user, page.page, page.page_size)


@router.put("/me/favorites/{listing_id}", status_code=204, operation_id="browse_add_favorite")
async def add_favorite(listing_id: UUID, db: Db, user: Saver) -> None:
    await engagement.add_favorite(db, user, listing_id)


@router.delete("/me/favorites/{listing_id}", status_code=204, operation_id="browse_remove_favorite")
async def remove_favorite(listing_id: UUID, db: Db, user: Saver) -> None:
    await engagement.remove_favorite(db, user, listing_id)


@router.get(
    "/me/saved-searches", response_model=list[SavedSearch], operation_id="browse_list_searches"
)
async def list_searches(db: Db, user: Saver) -> list[SavedSearch]:
    return await engagement.list_saved_searches(db, user["id"])


@router.post("/me/saved-searches", response_model=SavedSearch, operation_id="browse_create_search")
async def create_search(body: SavedSearchCreate, db: Db, user: Saver) -> SavedSearch:
    return await engagement.create_saved_search(db, user["id"], body)


@router.patch(
    "/me/saved-searches/{search_id}",
    response_model=SavedSearch,
    operation_id="browse_update_search",
)
async def update_search(
    search_id: UUID, body: SavedSearchUpdate, db: Db, user: Saver
) -> SavedSearch:
    return await engagement.update_saved_search(db, user["id"], search_id, body)


@router.delete(
    "/me/saved-searches/{search_id}", status_code=204, operation_id="browse_delete_search"
)
async def delete_search(search_id: UUID, db: Db, user: Saver) -> None:
    await engagement.delete_saved_search(db, user["id"], search_id)


@router.get(
    "/me/notifications", response_model=NotificationPage, operation_id="browse_notifications"
)
async def notifications(
    db: Db, user: Anyone, page: Paging, unread_only: bool = False
) -> NotificationPage:
    return await engagement.notifications(db, user["id"], unread_only, page.page, page.page_size)


@router.post("/me/notifications/read", status_code=204, operation_id="browse_mark_read")
async def mark_read(body: MarkRead, db: Db, user: Anyone) -> None:
    await engagement.mark_notifications_read(db, user["id"], body)
