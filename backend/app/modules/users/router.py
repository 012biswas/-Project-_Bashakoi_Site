"""HTTP routes for users (profile & settings)."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends

from app.core.deps import current_user, get_db
from app.modules.users.schemas import (
    BlockCreate,
    BlockedUser,
    DashboardResponse,
    PersonProfile,
    PreferencesPayload,
    ProfileResponse,
    ProfileUpdate,
    SettingsResponse,
    SettingsUpdate,
)
from app.modules.users.service import (
    block_user,
    get_dashboard,
    get_person,
    get_preferences,
    get_profile,
    get_settings,
    list_blocks,
    put_preferences,
    unblock_user,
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


@router.get(
    "/me/preferences", response_model=PreferencesPayload, operation_id="users_get_preferences"
)
async def read_preferences(
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> PreferencesPayload:
    return await get_preferences(db, user)


@router.put(
    "/me/preferences", response_model=PreferencesPayload, operation_id="users_put_preferences"
)
async def write_preferences(
    body: PreferencesPayload,
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> PreferencesPayload:
    return await put_preferences(db, user, body)


@router.get("/me/blocks", response_model=list[BlockedUser], operation_id="users_list_blocks")
async def read_blocks(
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> list[BlockedUser]:
    return await list_blocks(db, user["id"])


@router.post("/me/blocks", status_code=204, operation_id="users_block")
async def add_block(
    body: BlockCreate,
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> None:
    await block_user(db, user["id"], body.user_id)


@router.delete("/me/blocks/{user_id}", status_code=204, operation_id="users_unblock")
async def delete_block(
    user_id: UUID,
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> None:
    await unblock_user(db, user["id"], user_id)


@router.get("/me/dashboard", response_model=DashboardResponse, operation_id="users_dashboard")
async def read_dashboard(
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> DashboardResponse:
    return await get_dashboard(db, user)


@router.get("/users/{user_id}", response_model=PersonProfile, operation_id="users_get_person")
async def read_person(
    user_id: UUID,
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> PersonProfile:
    return await get_person(db, user, user_id)
