"""HTTP routes for browse."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends

from app.core.deps import get_db, pagination_params
from app.core.pagination import PageParams
from app.modules.browse.schemas import ListingDetail, ListingPage
from app.modules.browse.service import get_listing_detail, list_listings
from app.modules.privilege.schemas import Cap
from app.modules.privilege.service import require
from app.supabase_handler.handler import SupabaseHandler

router = APIRouter(tags=["browse"])


@router.get("/browse/listings", response_model=ListingPage, operation_id="browse_search_listings")
async def search_listings(
    page: Annotated[PageParams, Depends(pagination_params)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
    _user: Annotated[dict[str, Any], Depends(require(Cap.LISTING_BROWSE))],
    area_id: int | None = None,
    rent_min: float | None = None,
    rent_max: float | None = None,
    bedrooms_min: int | None = None,
    type_code: str | None = None,
) -> ListingPage:
    return await list_listings(
        db,
        page.page,
        page.page_size,
        area_id=area_id,
        rent_min=rent_min,
        rent_max=rent_max,
        bedrooms_min=bedrooms_min,
        type_code=type_code,
    )


@router.get(
    "/browse/listings/{listing_id}",
    response_model=ListingDetail,
    operation_id="browse_listing_detail",
)
async def listing_detail(
    listing_id: UUID,
    db: Annotated[SupabaseHandler, Depends(get_db)],
    _user: Annotated[dict[str, Any], Depends(require(Cap.LISTING_BROWSE))],
) -> ListingDetail:
    return await get_listing_detail(db, listing_id)
