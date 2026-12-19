"""Signup, login (with optional TOTP MFA), refresh, logout and EULA acceptance."""

from __future__ import annotations

import time
import uuid
from typing import Any

from app.core.deps import eula_pending
from app.core.errors import AppError, Conflict, NotFound, Unauthorized, Unprocessable
from app.modules.auth import repo
from app.modules.auth.schemas import AuthResponse, AuthUser, LoginRequest, SignupRequest
from app.modules.privilege.schemas import capabilities_for
from app.supabase_handler.handler import SupabaseHandler

MFA_CHALLENGE_TTL = 300.0
# challenge_id -> (expires, session dict, factor_id). Single-process, like the event bus.
_pending_mfa: dict[str, tuple[float, dict[str, Any], str]] = {}


async def signup(db: SupabaseHandler, body: SignupRequest) -> tuple[AuthResponse, str | None]:
    if body.eula_version and not await repo.eula_exists(db, body.eula_version):
        raise Unprocessable(
            "auth.eula_unknown", "Unknown terms version", {"eula_version": "unknown"}
        )
    try:
        created = await db.auth.create_user(body.email, body.password, body.role, body.full_name)
    except AppError:
        raise
    except Exception as exc:
        raise _map_auth_error(exc) from exc
    if body.eula_version:
        await repo.accept_eula(db, created["id"], body.eula_version)
    return await login(db, LoginRequest(email=body.email, password=body.password))


async def login(db: SupabaseHandler, body: LoginRequest) -> tuple[AuthResponse, str | None]:
    """Return (response, refresh_token). The router turns the refresh token into a cookie."""
    try:
        session = await db.auth.sign_in(str(body.email), body.password)
    except AppError:
        raise
    except Exception as exc:
        raise _map_auth_error(exc) from exc

    factor_id = await _verified_factor(db, session)
    if factor_id:
        _gc_pending()
        challenge_id = uuid.uuid4().hex
        _pending_mfa[challenge_id] = (time.monotonic() + MFA_CHALLENGE_TTL, session, factor_id)
        return AuthResponse(mfa_required=True, challenge_id=challenge_id), None
    return await _build_auth_response(db, session)


async def verify_mfa(
    db: SupabaseHandler, challenge_id: str, code: str
) -> tuple[AuthResponse, str | None]:
    pending = _pending_mfa.get(challenge_id)
    if pending is None or pending[0] < time.monotonic():
        _pending_mfa.pop(challenge_id, None)
        raise Unauthorized("auth.mfa_expired", "Sign in again to get a new code prompt")
    _, session, factor_id = pending
    try:
        upgraded = await db.auth.mfa_challenge_verify(
            session["access_token"], session.get("refresh_token"), factor_id, code
        )
    except Exception as exc:
        raise Unauthorized("auth.mfa_invalid", "That code is not correct") from exc
    _pending_mfa.pop(challenge_id, None)
    return await _build_auth_response(db, upgraded)


async def refresh(
    db: SupabaseHandler, refresh_token: str | None
) -> tuple[AuthResponse, str | None]:
    if not refresh_token:
        raise Unauthorized("auth.unauthorized", "Sign in required")
    try:
        session = await db.auth.refresh(refresh_token)
    except Exception as exc:
        raise Unauthorized("auth.unauthorized", "Session expired. Sign in again.") from exc
    return await _build_auth_response(db, session)


async def enroll_mfa(db: SupabaseHandler, access: str, refresh_token: str | None) -> dict[str, Any]:
    if not refresh_token:
        raise Unauthorized("auth.unauthorized", "Sign in again to set up two-step login")
    if await db.auth.mfa_verified_factor(access, refresh_token):
        raise Conflict("auth.mfa_enabled", "Two-step login is already on")
    return await db.auth.mfa_enroll(access, refresh_token)


async def confirm_mfa(
    db: SupabaseHandler, access: str, refresh_token: str | None, factor_id: str, code: str
) -> None:
    try:
        await db.auth.mfa_challenge_verify(access, refresh_token, factor_id, code)
    except Exception as exc:
        raise Unprocessable(
            "auth.mfa_invalid", "That code is not correct", {"code": "invalid"}
        ) from exc


async def mfa_enabled(db: SupabaseHandler, access: str, refresh_token: str | None) -> bool:
    if not refresh_token:
        return False
    return bool(await db.auth.mfa_verified_factor(access, refresh_token))


async def disable_mfa(db: SupabaseHandler, access: str, refresh_token: str | None) -> None:
    factor = await db.auth.mfa_verified_factor(access, refresh_token) if refresh_token else None
    if factor is None:
        raise NotFound("auth.mfa_not_enabled", "Two-step login is not on")
    await db.auth.mfa_unenroll(access, refresh_token, factor)


async def _verified_factor(db: SupabaseHandler, session: dict[str, Any]) -> str | None:
    try:
        return await db.auth.mfa_verified_factor(
            session["access_token"], session.get("refresh_token")
        )
    except Exception:
        return None  # MFA lookup must never lock a user out of plain login


async def _build_auth_response(
    db: SupabaseHandler, session: dict[str, Any]
) -> tuple[AuthResponse, str | None]:
    user_id, token = session.get("user_id"), session.get("access_token")
    if not user_id or not token:
        raise Unauthorized("auth.unauthorized", "Sign in required")
    row = await repo.get_user_row(db, user_id)
    if row is None:
        raise Unprocessable(
            "auth.profile_missing", "Account was created but the profile is not ready yet"
        )
    if row["account_status"] in {"suspended", "blacklisted", "removed"}:
        raise AppError(403, "auth.account_blocked", "This account is restricted")
    role = str(row["role"])
    user = AuthUser(
        id=row["id"],
        role=role,
        full_name=row["full_name"],
        email=session.get("email"),
        capabilities=capabilities_for(role),
    )
    return AuthResponse(access_token=token, user=user), session.get("refresh_token")


def _gc_pending() -> None:
    now = time.monotonic()
    for key in [k for k, v in _pending_mfa.items() if v[0] < now]:
        _pending_mfa.pop(key, None)


async def eula_status(db: SupabaseHandler, user_id: Any) -> bool:
    return await eula_pending(db, user_id)


def _map_auth_error(exc: Exception) -> AppError:
    message = str(exc).lower()
    if "already" in message and ("registered" in message or "exists" in message):
        return Conflict("auth.email_taken", "An account with this email already exists")
    if "invalid login" in message or "invalid credentials" in message:
        return Unauthorized("auth.invalid_credentials", "Email or password is incorrect")
    if "password" in message and ("weak" in message or "least" in message):
        return Unprocessable(
            "auth.weak_password", "Choose a stronger password", {"password": "too weak"}
        )
    return Unprocessable("auth.error", "Could not complete that request. Try again.")
