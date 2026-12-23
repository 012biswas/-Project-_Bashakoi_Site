"""HTTP routes for the map view."""

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query

from app.core.deps import get_db
from app.modules.browse.filters import ListingFilter
from app.modules.map import service
from app.modules.map.schemas import FeatureCollection, HeatPoint, MarkersResponse
from app.modules.privilege.schemas import Cap
from app.modules.privilege.service import require
from app.supabase_handler.handler import SupabaseHandler

router = APIRouter(tags=["map"])

Db = Annotated[SupabaseHandler, Depends(get_db)]
Browser = Annotated[dict[str, Any], Depends(require(Cap.LISTING_BROWSE))]
Filters = Annotated[ListingFilter, Query()]


@router.get("/map/markers", response_model=MarkersResponse, operation_id="map_markers")
async def markers(filters: Filters, db: Db, user: Browser) -> MarkersResponse:
    return await service.markers(db, filters, user)


@router.get("/map/areas", response_model=FeatureCollection, operation_id="map_areas")
async def areas(db: Db, _user: Browser) -> FeatureCollection:
    return await service.areas_geojson(db)


@router.get("/map/heatmap", response_model=list[HeatPoint], operation_id="map_heatmap")
async def heatmap(
    filters: Filters,
    db: Db,
    user: Browser,
    metric: Literal["density", "rent"] = "density",
) -> list[HeatPoint]:
    return await service.heatmap(db, filters, user, metric)
