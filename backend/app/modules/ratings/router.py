"""HTTP routes for ratings, reputation and reports."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends

from app.core.deps import current_user, get_db, pagination_params
from app.core.pagination import PageParams
from app.modules.privilege.schemas import Cap
from app.modules.privilege.service import require
from app.modules.ratings import service
from app.modules.ratings.schemas import (
    Eligibility,
    RatingCreate,
    RatingCreated,
    RatingsPage,
    ReportCreate,
    ReportCreated,
)
from app.supabase_handler.handler import SupabaseHandler

router = APIRouter(tags=["ratings"])

Db = Annotated[SupabaseHandler, Depends(get_db)]
User = Annotated[dict[str, Any], Depends(current_user)]
Rater = Annotated[dict[str, Any], Depends(require(Cap.RATE))]


@router.get("/ratings/eligibility", response_model=Eligibility, operation_id="ratings_eligibility")
async def eligibility(
    ratee_id: UUID, user: Rater, db: Db, listing_id: UUID | None = None
) -> Eligibility:
    result, _ = await service.eligibility(db, user["id"], ratee_id, listing_id)
    return result


@router.post("/ratings", response_model=RatingCreated, operation_id="ratings_create")
async def create_rating(body: RatingCreate, user: Rater, db: Db) -> RatingCreated:
    return await service.create_rating(db, user["id"], body)


@router.get("/users/{user_id}/ratings", response_model=RatingsPage, operation_id="ratings_for_user")
async def user_ratings(
    user_id: UUID, user: User, db: Db, page: Annotated[PageParams, Depends(pagination_params)]
) -> RatingsPage:
    return await service.list_ratings(db, user["id"], user_id, page.page, page.page_size)


@router.post("/reports", response_model=ReportCreated, operation_id="reports_create")
async def create_report(body: ReportCreate, user: User, db: Db) -> ReportCreated:
    return await service.create_report(db, user["id"], body)
