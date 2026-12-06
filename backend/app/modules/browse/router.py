"""HTTP routes for browse."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.core.deps import get_db, pagination_params
from app.core.pagination import PageParams
from app.modules.browse.schemas import ListingPage
from app.modules.browse.service import list_listings
from app.modules.privilege.schemas import Cap
from app.modules.privilege.service import require
from app.supabase_handler.handler import SupabaseHandler

router = APIRouter(tags=["browse"])


@router.get("/browse/listings", response_model=ListingPage, operation_id="browse_search_listings")
async def search_listings(
    page: Annotated[PageParams, Depends(pagination_params)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
    _user: Annotated[dict[str, Any], Depends(require(Cap.LISTING_BROWSE))],
) -> ListingPage:
    return await list_listings(db, page.page, page.page_size)
