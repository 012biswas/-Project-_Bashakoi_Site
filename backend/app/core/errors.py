from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

log = logging.getLogger("bashakoi")


class AppError(Exception):
    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        fields: dict[str, str] | None = None,
    ) -> None:
        self.status = status
        self.code = code
        self.message = message
        self.fields = fields
        super().__init__(message)


class Unauthorized(AppError):
    def __init__(self, code: str, message: str, fields: dict[str, str] | None = None) -> None:
        super().__init__(401, code, message, fields)


class NotFound(AppError):
    def __init__(self, code: str, message: str, fields: dict[str, str] | None = None) -> None:
        super().__init__(404, code, message, fields)


class Forbidden(AppError):
    def __init__(self, code: str, message: str, fields: dict[str, str] | None = None) -> None:
        super().__init__(403, code, message, fields)


class Conflict(AppError):
    def __init__(self, code: str, message: str, fields: dict[str, str] | None = None) -> None:
        super().__init__(409, code, message, fields)


class Unprocessable(AppError):
    def __init__(self, code: str, message: str, fields: dict[str, str] | None = None) -> None:
        super().__init__(422, code, message, fields)


# constraint name -> (field, friendly message)
CONSTRAINT_MESSAGES: dict[str, tuple[str | None, str]] = {
    "chk_users_phone_bd": ("phone", "Enter a valid Bangladeshi mobile number"),
    "users_phone_key": ("phone", "This phone number is already in use"),
    "chk_floor_within_building": ("floor_number", "Floor cannot be higher than total floors"),
    "chk_pref_budget": ("budget_min", "Minimum budget cannot exceed maximum budget"),
    "chk_pref_size": ("min_size_sqft", "Minimum size cannot exceed maximum size"),
    "chk_booking_hold": (None, "Hold expiry must be in the future"),
    "chk_tenancy_dates": ("lease_end_date", "Lease end cannot be before handover"),
    "chk_rating_not_self": (None, "You cannot rate yourself"),
    "chk_rating_evidence": (None, "You have no interaction with this user to rate"),
    "uq_booking_one_active_per_listing": (None, "This listing already has an active booking"),
    "uq_tenancy_one_active_per_listing": (None, "This listing already has an active tenancy"),
    "uq_property_cover": (None, "This property already has a cover photo"),
}
_UNIQUE_RATING = (
    "uq_rating_tenancy",
    "uq_rating_booking",
    "uq_rating_inquiry",
    "uq_rating_conversation",
)


def map_db_error(exc: Exception) -> AppError:
    """Convert asyncpg exceptions into AppError. Routers never catch DB errors themselves."""
    if isinstance(exc, AppError):
        return exc
    try:
        import asyncpg
    except ImportError:  # pragma: no cover
        return Unprocessable("db.error", "Database error")

    name = getattr(exc, "constraint_name", None) or ""
    column = getattr(exc, "column_name", None)

    if isinstance(exc, asyncpg.CheckViolationError):
        field, msg = CONSTRAINT_MESSAGES.get(name, (None, _humanise_check(name)))
        return Unprocessable("db.check_violation", msg, {field: msg} if field else None)
    if isinstance(exc, asyncpg.UniqueViolationError):
        if name in _UNIQUE_RATING:
            return Conflict("rating.duplicate", "You have already rated this interaction")
        field, msg = CONSTRAINT_MESSAGES.get(name, (None, "That record already exists"))
        return Conflict("db.unique_violation", msg, {field: msg} if field else None)
    if isinstance(exc, asyncpg.ForeignKeyViolationError):
        return Conflict("db.foreign_key", "A referenced record does not exist or is in use")
    if isinstance(exc, asyncpg.NotNullViolationError):
        msg = f"{column or 'A required field'} is required"
        return Unprocessable("db.not_null", msg, {column: msg} if column else None)
    if isinstance(exc, asyncpg.RaiseError | asyncpg.DataError):
        return Unprocessable("db.invalid", str(exc) or "Invalid data")
    log.exception("unmapped database error", exc_info=exc)
    return AppError(500, "db.error", "Database error")


def _humanise_check(name: str) -> str:
    return "That value is not allowed" if not name else f"Invalid value ({name})"


def _error_body(err: AppError) -> dict[str, Any]:
    body: dict[str, Any] = {"code": err.code, "message": err.message}
    if err.fields:
        body["fields"] = err.fields
    return {"error": body}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status, content=_error_body(exc))

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        fields = {
            ".".join(str(p) for p in e["loc"] if p not in ("body", "query", "path")): e["msg"]
            for e in exc.errors()
        }
        err = Unprocessable("validation.failed", "Some fields are invalid", fields)
        return JSONResponse(status_code=422, content=_error_body(err))

    @app.exception_handler(Exception)
    async def unhandled_handler(_request: Request, exc: Exception) -> JSONResponse:
        try:
            import asyncpg

            if isinstance(exc, asyncpg.PostgresError):
                err = map_db_error(exc)
                return JSONResponse(status_code=err.status, content=_error_body(err))
        except ImportError:  # pragma: no cover
            pass
        log.exception("unhandled error", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={"error": {"code": "internal", "message": "Internal server error"}},
        )
