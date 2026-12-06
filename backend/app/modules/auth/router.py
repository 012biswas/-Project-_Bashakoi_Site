"""HTTP routes for auth."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.deps import current_user, get_db
from app.modules.auth.schemas import AuthResponse, LoginRequest, MeResponse, SignupRequest
from app.modules.auth.service import login as login_user
from app.modules.auth.service import signup as signup_user
from app.supabase_handler.handler import SupabaseHandler

router = APIRouter(tags=["auth"])


@router.post("/auth/signup", response_model=AuthResponse, operation_id="auth_signup")
async def signup(
    body: SignupRequest,
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> AuthResponse:
    return await signup_user(db, body)


@router.post("/auth/login", response_model=AuthResponse, operation_id="auth_login")
async def login(
    body: LoginRequest,
    db: Annotated[SupabaseHandler, Depends(get_db)],
) -> AuthResponse:
    return await login_user(db, body)


@router.get("/me", response_model=MeResponse, operation_id="auth_me")
async def me(user: Annotated[dict, Depends(current_user)]) -> MeResponse:
    return MeResponse.model_validate(user)
