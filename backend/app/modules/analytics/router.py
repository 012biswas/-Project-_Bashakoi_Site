"""HTTP routes for rental analytics."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from app.core.deps import current_user, get_db
from app.modules.analytics import service
from app.modules.analytics.schemas import AreaDetail, AreaMetric, AreaStat, CitySummary
from app.supabase_handler.handler import SupabaseHandler

router = APIRouter(tags=["analytics"])

Db = Annotated[SupabaseHandler, Depends(get_db)]
User = Annotated[dict[str, Any], Depends(current_user)]


@router.get("/analytics/summary", response_model=CitySummary, operation_id="analytics_summary")
async def summary(_user: User, db: Db) -> CitySummary:
    return await service.summary(db)


@router.get("/analytics/areas", response_model=list[AreaStat], operation_id="analytics_areas")
async def areas(
    _user: User,
    db: Db,
    metric: AreaMetric = "median_rent",
    order: Annotated[str, Query(pattern="^(asc|desc)$")] = "desc",
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[AreaStat]:
    return await service.ranked_areas(db, metric, order == "desc", limit)


@router.get(
    "/analytics/areas/{area_id}", response_model=AreaDetail, operation_id="analytics_area_detail"
)
async def area_detail(
    area_id: int, _user: User, db: Db, days: Annotated[int, Query(ge=1, le=365)] = 90
) -> AreaDetail:
    return await service.area_detail(db, area_id, days)
