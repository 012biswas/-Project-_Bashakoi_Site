"""HTTP routes for the comparator."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends

from app.core.deps import get_db
from app.modules.compare import service
from app.modules.compare.schemas import (
    CompareRequest,
    CompareResponse,
    ComparisonCreate,
    ComparisonSet,
)
from app.modules.privilege.schemas import Cap
from app.modules.privilege.service import require
from app.supabase_handler.handler import SupabaseHandler

router = APIRouter(tags=["compare"])

Db = Annotated[SupabaseHandler, Depends(get_db)]
Browser = Annotated[dict[str, Any], Depends(require(Cap.LISTING_BROWSE))]


@router.post("/compare", response_model=CompareResponse, operation_id="compare_items")
async def compare(body: CompareRequest, user: Browser, db: Db) -> CompareResponse:
    return await service.compare(db, user, body)


@router.get("/me/comparisons", response_model=list[ComparisonSet], operation_id="compare_list_sets")
async def list_sets(user: Browser, db: Db) -> list[ComparisonSet]:
    return await service.list_sets(db, user["id"])


@router.post("/me/comparisons", response_model=ComparisonSet, operation_id="compare_save_set")
async def save_set(body: ComparisonCreate, user: Browser, db: Db) -> ComparisonSet:
    return await service.save_set(db, user["id"], body)


@router.delete(
    "/me/comparisons/{comparison_id}", status_code=204, operation_id="compare_delete_set"
)
async def delete_set(comparison_id: UUID, user: Browser, db: Db) -> None:
    await service.delete_set(db, user["id"], comparison_id)
