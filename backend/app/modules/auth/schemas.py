"""Pydantic schemas for auth."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    full_name: str = Field(min_length=1, max_length=120)
    role: Literal["tenant", "host"]
    eula_version: str | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class AuthUser(BaseModel):
    id: UUID
    role: str
    full_name: str
    email: str | None = None
    capabilities: list[str]


class MeResponse(AuthUser):
    eula_required: bool = False


class AuthResponse(BaseModel):
    """Session, or ``mfa_required`` with a ``challenge_id`` to finish via /auth/mfa/verify."""

    access_token: str | None = None
    token_type: str = "bearer"
    user: AuthUser | None = None
    mfa_required: bool = False
    challenge_id: str | None = None


class MfaVerifyRequest(BaseModel):
    challenge_id: str
    code: str = Field(min_length=6, max_length=8)


class MfaEnrollResponse(BaseModel):
    factor_id: str
    uri: str
    secret: str


class MfaEnrollConfirm(BaseModel):
    factor_id: str
    code: str = Field(min_length=6, max_length=8)


class MfaStatus(BaseModel):
    enabled: bool


class PasswordResetRequest(BaseModel):
    email: EmailStr


class EulaCurrent(BaseModel):
    version: str
    document_url: str
    effective_from: datetime


class EulaAccept(BaseModel):
    version: str


class Ok(BaseModel):
    ok: bool = True
