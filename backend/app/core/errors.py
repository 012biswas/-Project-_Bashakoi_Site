from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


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


def map_db_error(exc: Exception) -> AppError:
    """Map asyncpg / DB exceptions to AppError. Full mapping lands in I0 implementation."""
    return Unprocessable("db.error", str(exc) or "Database error")


def _error_body(err: AppError) -> dict[str, Any]:
    body: dict[str, Any] = {"code": err.code, "message": err.message}
    if err.fields:
        body["fields"] = err.fields
    return {"error": body}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status, content=_error_body(exc))

    @app.exception_handler(Exception)
    async def unhandled_handler(_request: Request, exc: Exception) -> JSONResponse:
        # Soft stub: do not leak internals once I0 hardens logging.
        return JSONResponse(
            status_code=500,
            content={"error": {"code": "internal", "message": "Internal server error"}},
        )
