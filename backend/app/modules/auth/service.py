"""Signup and login against Supabase Auth, then the local users row."""

from __future__ import annotations

from app.core.errors import AppError, Conflict, Unauthorized, Unprocessable
from app.modules.auth.schemas import AuthResponse, AuthUser, LoginRequest, SignupRequest
from app.modules.privilege.schemas import ROLE_CAPS
from app.supabase_handler.handler import SupabaseHandler


async def signup(db: SupabaseHandler, body: SignupRequest) -> AuthResponse:
    try:
        await db.auth.create_user(body.email, body.password, body.role, body.full_name)
    except AppError:
        raise
    except Exception as exc:
        raise _map_auth_error(exc) from exc
    return await login(db, LoginRequest(email=body.email, password=body.password))


async def login(db: SupabaseHandler, body: LoginRequest) -> AuthResponse:
    try:
        session = await db.auth.sign_in(str(body.email), body.password)
    except AppError:
        raise
    except Exception as exc:
        raise _map_auth_error(exc) from exc
    return await _build_auth_response(db, session)


async def _build_auth_response(db: SupabaseHandler, session: dict[str, str | None]) -> AuthResponse:
    user_id = session.get("user_id")
    token = session.get("access_token")
    if not user_id or not token:
        raise Unauthorized("auth.unauthorized", "Sign in required")
    row = await db.fetchrow(
        "select id, role, full_name from users where id = $1",
        user_id,
    )
    if row is None:
        raise Unprocessable(
            "auth.profile_missing",
            "Account was created but the profile is not ready yet",
        )
    role = str(row["role"])
    user = AuthUser(
        id=row["id"],
        role=role,
        full_name=row["full_name"],
        email=session.get("email"),
        capabilities=sorted(cap.value for cap in ROLE_CAPS.get(role, set())),
    )
    return AuthResponse(access_token=token, user=user)


def _map_auth_error(exc: Exception) -> AppError:
    message = str(exc).lower()
    if "already" in message and "registered" in message:
        return Conflict("auth.email_taken", "An account with this email already exists")
    if "invalid login" in message or "invalid credentials" in message:
        return Unauthorized("auth.invalid_credentials", "Email or password is incorrect")
    return Unprocessable("auth.error", "Could not complete that request. Try again.")
