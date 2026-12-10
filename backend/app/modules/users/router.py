"""HTTP routes for users (profile & settings)."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from app.core.deps import current_user, get_db
from app.modules.users.schemas import (
    ProfileResponse,
    ProfileUpdate,
    SettingsResponse,
    SettingsUpdate,
)
from app.modules.users.service import (
    get_profile,
    get_settings,
    update_profile,
    update_settings,
)
from app.supabase_handler.handler import SupabaseHandler

router = APIRouter(tags=["users"])


@router.get("/me/profile", response_model=ProfileResponse, operation_id="users_get_profile")
async def read_profile(
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> ProfileResponse:
    return await get_profile(db, user["id"])


@router.patch("/me/profile", response_model=ProfileResponse, operation_id="users_update_profile")
async def patch_profile(
    body: ProfileUpdate,
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> ProfileResponse:
    return await update_profile(db, user["id"], user["role"], body)


@router.get("/me/settings", response_model=SettingsResponse, operation_id="users_get_settings")
async def read_settings(
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> SettingsResponse:
    return await get_settings(db, user["id"])


@router.patch("/me/settings", response_model=SettingsResponse, operation_id="users_update_settings")
async def patch_settings(
    body: SettingsUpdate,
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> SettingsResponse:
    return await update_settings(db, user["id"], body)
