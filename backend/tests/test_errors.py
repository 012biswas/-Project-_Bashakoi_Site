import asyncpg

from app.core.errors import AppError, map_db_error


def _exc(cls: type, constraint: str | None = None) -> Exception:
    exc = cls("db message")
    exc.constraint_name = constraint
    return exc


def test_check_violation_maps_to_422_with_field_message() -> None:
    err = map_db_error(_exc(asyncpg.CheckViolationError, "chk_users_phone_bd"))
    assert err.status == 422
    assert err.message == "Enter a valid Bangladeshi mobile number"
    assert err.fields == {"phone": "Enter a valid Bangladeshi mobile number"}


def test_floor_constraint_is_friendly() -> None:
    err = map_db_error(_exc(asyncpg.CheckViolationError, "chk_floor_within_building"))
    assert err.status == 422 and "total floors" in err.message


def test_unique_violation_maps_to_409() -> None:
    assert map_db_error(_exc(asyncpg.UniqueViolationError, "x")).status == 409


def test_duplicate_rating_has_its_own_code() -> None:
    err = map_db_error(_exc(asyncpg.UniqueViolationError, "uq_rating_tenancy"))
    assert err.status == 409 and err.code == "rating.duplicate"


def test_active_booking_conflict_message() -> None:
    err = map_db_error(_exc(asyncpg.UniqueViolationError, "uq_booking_one_active_per_listing"))
    assert err.status == 409 and "booking" in err.message


def test_foreign_key_is_409() -> None:
    assert map_db_error(_exc(asyncpg.ForeignKeyViolationError)).status == 409


def test_app_error_passes_through() -> None:
    original = AppError(418, "x.y", "teapot")
    assert map_db_error(original) is original


async def test_error_body_shape(client) -> None:  # noqa: ANN001
    res = await client.get("/api/v1/me")
    assert res.status_code == 401
    assert set(res.json()["error"]) >= {"code", "message"}


async def test_validation_errors_use_the_same_shape(client) -> None:  # noqa: ANN001
    res = await client.post("/api/v1/auth/login", json={"email": "not-an-email", "password": "x"})
    assert res.status_code == 422
    body = res.json()["error"]
    assert body["code"] == "validation.failed" and "email" in body["fields"]
