"""HTTP routes for host listings and reference metadata."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile

from app.core.deps import get_db
from app.modules.listings import service
from app.modules.listings.schemas import (
    HostListingDetail,
    HostListingItem,
    InterestedTenant,
    ListingCreate,
    ListingUpdate,
    MediaResponse,
    MediaUpdate,
    ReferenceData,
    StateChangeRequest,
    StateChangeResponse,
)
from app.modules.privilege.schemas import Cap
from app.modules.privilege.service import require
from app.supabase_handler.handler import SupabaseHandler

router = APIRouter(tags=["listings"])

Db = Annotated[SupabaseHandler, Depends(get_db)]
Host = Annotated[dict[str, Any], Depends(require(Cap.LISTING_CREATE))]


@router.get("/meta/reference", response_model=ReferenceData, operation_id="meta_reference")
async def meta_reference(db: Db) -> ReferenceData:
    return await service.get_reference_data(db)


@router.get("/me/listings", response_model=list[HostListingItem], operation_id="listings_mine")
async def my_listings(user: Host, db: Db) -> list[HostListingItem]:
    return await service.list_host_listings(db, user["id"])


@router.post("/listings", response_model=HostListingItem, operation_id="listings_create")
async def post_listing(body: ListingCreate, user: Host, db: Db) -> HostListingItem:
    return await service.create_listing(db, user["id"], body)


@router.get(
    "/listings/{listing_id}", response_model=HostListingDetail, operation_id="listings_get_own"
)
async def read_own_listing(listing_id: UUID, user: Host, db: Db) -> HostListingDetail:
    return await service.get_host_listing(db, user["id"], listing_id)


@router.patch(
    "/listings/{listing_id}", response_model=HostListingDetail, operation_id="listings_update"
)
async def patch_listing(
    listing_id: UUID, body: ListingUpdate, user: Host, db: Db
) -> HostListingDetail:
    return await service.update_listing(db, user["id"], listing_id, body)


@router.delete("/listings/{listing_id}", status_code=204, operation_id="listings_delete")
async def remove_listing(listing_id: UUID, user: Host, db: Db) -> None:
    await service.delete_listing(db, user["id"], listing_id)


@router.post(
    "/listings/{listing_id}/state",
    response_model=StateChangeResponse,
    operation_id="listings_change_state",
)
async def post_listing_state(
    listing_id: UUID, body: StateChangeRequest, user: Host, db: Db
) -> StateChangeResponse:
    return await service.change_listing_state(db, user["id"], listing_id, body)


@router.post(
    "/listings/{listing_id}/media",
    response_model=MediaResponse,
    operation_id="listings_upload_media",
)
async def post_listing_media(
    listing_id: UUID, file: Annotated[UploadFile, File(...)], user: Host, db: Db
) -> MediaResponse:
    return await service.upload_media(db, user["id"], listing_id, await file.read(), file.filename)


@router.patch(
    "/listings/{listing_id}/media/{media_id}",
    response_model=MediaResponse,
    operation_id="listings_update_media",
)
async def patch_media(
    listing_id: UUID, media_id: UUID, body: MediaUpdate, user: Host, db: Db
) -> MediaResponse:
    return await service.update_media(db, user["id"], listing_id, media_id, body)


@router.delete(
    "/listings/{listing_id}/media/{media_id}", status_code=204, operation_id="listings_delete_media"
)
async def remove_media(listing_id: UUID, media_id: UUID, user: Host, db: Db) -> None:
    await service.delete_media(db, user["id"], listing_id, media_id)


@router.get(
    "/listings/{listing_id}/interested",
    response_model=list[InterestedTenant],
    operation_id="listings_interested",
)
async def interested(listing_id: UUID, user: Host, db: Db) -> list[InterestedTenant]:
    return await service.list_interested(db, user["id"], listing_id)
