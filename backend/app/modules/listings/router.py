"""HTTP routes for host listings and reference metadata."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile

from app.core.deps import get_db
from app.modules.listings.schemas import (
    HostListingDetail,
    HostListingItem,
    ListingCreate,
    ListingUpdate,
    MediaResponse,
    ReferenceData,
    StateChangeRequest,
)
from app.modules.listings.service import (
    change_listing_state,
    create_listing,
    get_host_listing,
    get_reference_data,
    list_host_listings,
    update_listing,
    upload_media,
)
from app.modules.privilege.schemas import Cap
from app.modules.privilege.service import require
from app.supabase_handler.handler import SupabaseHandler

router = APIRouter(tags=["listings"])


@router.get("/meta/reference", response_model=ReferenceData, operation_id="meta_reference")
async def meta_reference(db: Annotated[SupabaseHandler, Depends(get_db)]) -> ReferenceData:
    return await get_reference_data(db)


@router.get(
    "/me/listings", response_model=list[HostListingItem], operation_id="listings_my_listings"
)
async def my_listings(
    user: Annotated[dict[str, Any], Depends(require(Cap.LISTING_CREATE))],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> list[HostListingItem]:
    return await list_host_listings(db, user["id"])


@router.post("/listings", response_model=HostListingItem, operation_id="listings_create")
async def post_listing(
    body: ListingCreate,
    user: Annotated[dict[str, Any], Depends(require(Cap.LISTING_CREATE))],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> HostListingItem:
    return await create_listing(db, user["id"], body)


@router.get(
    "/listings/{listing_id}",
    response_model=HostListingDetail,
    operation_id="listings_get_own",
)
async def read_own_listing(
    listing_id: UUID,
    user: Annotated[dict[str, Any], Depends(require(Cap.LISTING_CREATE))],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> HostListingDetail:
    return await get_host_listing(db, user["id"], listing_id)


@router.patch(
    "/listings/{listing_id}",
    response_model=HostListingDetail,
    operation_id="listings_update",
)
async def patch_listing(
    listing_id: UUID,
    body: ListingUpdate,
    user: Annotated[dict[str, Any], Depends(require(Cap.LISTING_CREATE))],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> HostListingDetail:
    return await update_listing(db, user["id"], listing_id, body)


@router.post(
    "/listings/{listing_id}/state",
    response_model=dict[str, str],
    operation_id="listings_change_state",
)
async def post_listing_state(
    listing_id: UUID,
    body: StateChangeRequest,
    user: Annotated[dict[str, Any], Depends(require(Cap.LISTING_CREATE))],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> dict[str, str]:
    return await change_listing_state(db, user["id"], listing_id, body)


@router.post(
    "/listings/{listing_id}/media",
    response_model=MediaResponse,
    operation_id="listings_upload_media",
)
async def post_listing_media(
    listing_id: UUID,
    file: Annotated[UploadFile, File(...)],
    user: Annotated[dict[str, Any], Depends(require(Cap.LISTING_CREATE))],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> MediaResponse:
    data = await file.read()
    return await upload_media(
        db, user["id"], listing_id, data, file.content_type or "", file.filename
    )
