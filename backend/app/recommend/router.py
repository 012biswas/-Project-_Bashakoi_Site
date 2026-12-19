"""HTTP routes for recommendations (best-fit listings and best-fit tenants)."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.core.deps import get_db
from app.modules.browse import service as browse_service
from app.modules.browse.filters import ListingFilter
from app.modules.browse.schemas import ListingPage
from app.modules.privilege.schemas import Cap, Tier
from app.modules.privilege.service import redact, require, tier_for
from app.modules.users.schemas import PersonProfile
from app.recommend import service
from app.supabase_handler.handler import SupabaseHandler

router = APIRouter(tags=["recommend"])

Db = Annotated[SupabaseHandler, Depends(get_db)]
Limit = Annotated[int, Query(ge=1, le=50)]


@router.get(
    "/recommendations/listings", response_model=ListingPage, operation_id="recommend_listings"
)
async def listings(
    db: Db, user: Annotated[dict[str, Any], Depends(require(Cap.LISTING_SAVE))], limit: Limit = 20
) -> ListingPage:
    await service.ensure_fresh(db, user["id"])
    f = ListingFilter(sort="match", page_size=limit)
    items, total = await browse_service.search_cards(db, f, user)
    return ListingPage(items=items, total=total, page=1, page_size=limit)


async def _tenants(db: SupabaseHandler, user: dict[str, Any], listing_id: UUID, limit: int):
    rows = await service.best_tenants(db, user, listing_id, limit)
    out = []
    for row in rows:
        tier = await tier_for(db, user, row["id"], "tenant")
        tier = Tier.MATCHED if tier == Tier.PUBLIC else tier
        out.append(PersonProfile.model_validate(redact("person", row, user, tier)))
    return out


@router.get(
    "/recommendations/tenants",
    response_model=list[PersonProfile],
    operation_id="recommend_tenants",
)
async def tenants(
    listing_id: UUID,
    db: Db,
    user: Annotated[dict[str, Any], Depends(require(Cap.LISTING_BROWSE))],
    limit: Limit = 20,
) -> list[PersonProfile]:
    return await _tenants(db, user, listing_id, limit)


@router.get(
    "/browse/tenants", response_model=list[PersonProfile], operation_id="browse_recommended_tenants"
)
async def browse_tenants(
    listing_id: UUID,
    db: Db,
    user: Annotated[dict[str, Any], Depends(require(Cap.LISTING_BROWSE))],
    limit: Limit = 20,
) -> list[PersonProfile]:
    """Alias of /recommendations/tenants: implemented once."""
    return await _tenants(db, user, listing_id, limit)


@router.post("/recommendations/refresh", status_code=204, operation_id="recommend_refresh")
async def refresh(db: Db, _admin: Annotated[dict[str, Any], Depends(require(Cap.ADMIN))]) -> None:
    await service.refresh_all_tenants(db)
