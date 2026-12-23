"""HTTP routes for auth, MFA and EULA."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, Response
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings
from app.core.deps import current_user, current_user_lenient, eula_pending, get_db
from app.core.errors import NotFound
from app.modules.auth import repo, service
from app.modules.auth.schemas import (
    AuthResponse,
    EulaAccept,
    EulaCurrent,
    LoginRequest,
    MeResponse,
    MfaEnrollConfirm,
    MfaEnrollResponse,
    MfaStatus,
    MfaVerifyRequest,
    Ok,
    PasswordResetRequest,
    SignupRequest,
)
from app.supabase_handler.handler import SupabaseHandler

limiter = Limiter(key_func=get_remote_address)
router = APIRouter(tags=["auth"])

REFRESH_COOKIE = "refresh"
RATE = settings.auth_rate_limit
Db = Annotated[SupabaseHandler, Depends(get_db)]


def _set_cookie(response: Response, token: str | None) -> None:
    if token:
        response.set_cookie(
            REFRESH_COOKIE,
            token,
            httponly=True,
            secure=settings.cookie_secure,
            samesite="lax",
            max_age=60 * 60 * 24 * 30,
            path="/api/v1/auth",
        )


@router.get("/eula/current", response_model=EulaCurrent, operation_id="auth_current_eula")
async def current_eula(db: Db) -> EulaCurrent:
    row = await repo.current_eula(db)
    if row is None:
        raise NotFound("eula.none", "No terms are published yet")
    return EulaCurrent.model_validate(row)


@router.post("/eula/accept", response_model=Ok, operation_id="auth_accept_eula")
async def accept_eula(
    body: EulaAccept, user: Annotated[dict[str, Any], Depends(current_user_lenient)], db: Db
) -> Ok:
    if not await repo.eula_exists(db, body.version):
        raise NotFound("eula.unknown", "Unknown terms version")
    await repo.accept_eula(db, user["id"], body.version)
    return Ok()


@router.post("/auth/signup", response_model=AuthResponse, operation_id="auth_signup")
@limiter.limit(RATE)
async def signup(request: Request, response: Response, body: SignupRequest, db: Db) -> AuthResponse:
    result, refresh = await service.signup(db, body)
    _set_cookie(response, refresh)
    return result


@router.post("/auth/login", response_model=AuthResponse, operation_id="auth_login")
@limiter.limit(RATE)
async def login(request: Request, response: Response, body: LoginRequest, db: Db) -> AuthResponse:
    result, refresh = await service.login(db, body)
    _set_cookie(response, refresh)
    return result


@router.post("/auth/mfa/verify", response_model=AuthResponse, operation_id="auth_mfa_verify")
@limiter.limit(RATE)
async def mfa_verify(
    request: Request, response: Response, body: MfaVerifyRequest, db: Db
) -> AuthResponse:
    result, refresh = await service.verify_mfa(db, body.challenge_id, body.code)
    _set_cookie(response, refresh)
    return result


@router.post("/auth/refresh", response_model=AuthResponse, operation_id="auth_refresh")
@limiter.limit(RATE)
async def refresh(request: Request, response: Response, db: Db) -> AuthResponse:
    result, new_refresh = await service.refresh(db, request.cookies.get(REFRESH_COOKIE))
    _set_cookie(response, new_refresh)
    return result


@router.post("/auth/logout", response_model=Ok, operation_id="auth_logout")
async def logout(request: Request, response: Response, db: Db) -> Ok:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        await db.auth.sign_out(auth[7:].strip())
    response.delete_cookie(REFRESH_COOKIE, path="/api/v1/auth")
    return Ok()


@router.post("/auth/password/reset", response_model=Ok, operation_id="auth_password_reset")
@limiter.limit(RATE)
async def password_reset(request: Request, body: PasswordResetRequest, db: Db) -> Ok:
    try:
        await db.auth.reset_password(str(body.email))
    except Exception:
        pass  # never reveal whether the email exists
    return Ok()


@router.get("/auth/mfa", response_model=MfaStatus, operation_id="auth_mfa_status")
async def mfa_status(
    request: Request, user: Annotated[dict[str, Any], Depends(current_user)], db: Db
) -> MfaStatus:
    enabled = await service.mfa_enabled(db, user["token"], request.cookies.get(REFRESH_COOKIE))
    return MfaStatus(enabled=enabled)


@router.post("/auth/mfa/enroll", response_model=MfaEnrollResponse, operation_id="auth_mfa_enroll")
async def mfa_enroll(
    request: Request, user: Annotated[dict[str, Any], Depends(current_user)], db: Db
) -> MfaEnrollResponse:
    data = await service.enroll_mfa(db, user["token"], request.cookies.get(REFRESH_COOKIE))
    return MfaEnrollResponse.model_validate(data)


@router.post("/auth/mfa/enroll/confirm", response_model=Ok, operation_id="auth_mfa_confirm")
async def mfa_confirm(
    request: Request,
    body: MfaEnrollConfirm,
    user: Annotated[dict[str, Any], Depends(current_user)],
    db: Db,
) -> Ok:
    await service.confirm_mfa(
        db, user["token"], request.cookies.get(REFRESH_COOKIE), body.factor_id, body.code
    )
    return Ok()


@router.delete("/auth/mfa", response_model=Ok, operation_id="auth_mfa_disable")
async def mfa_disable(
    request: Request, user: Annotated[dict[str, Any], Depends(current_user)], db: Db
) -> Ok:
    await service.disable_mfa(db, user["token"], request.cookies.get(REFRESH_COOKIE))
    return Ok()


@router.get("/me", response_model=MeResponse, operation_id="auth_me")
async def me(user: Annotated[dict[str, Any], Depends(current_user_lenient)], db: Db) -> MeResponse:
    required = await eula_pending(db, user["id"])
    return MeResponse.model_validate({**user, "eula_required": required})
