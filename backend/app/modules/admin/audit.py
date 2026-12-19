"""``@audited`` decorator: every admin write leaves an audit_log row."""

from __future__ import annotations

import functools
import inspect
from collections.abc import Awaitable, Callable
from typing import Any

from app.supabase_handler.handler import SupabaseHandler


def _entity_id(value: Any) -> str | None:
    if value is None:
        return None
    for attr in ("action_id", "report_id", "request_id", "listing_id", "batch_id", "id"):
        if hasattr(value, attr):
            return str(getattr(value, attr))
        if isinstance(value, dict) and attr in value:
            return str(value[attr])
    return str(value)


def audited(
    action: str, entity_type: str, entity_arg: str | None = None
) -> Callable[[Callable[..., Awaitable[Any]]], Callable[..., Awaitable[Any]]]:
    """Decorate ``async def fn(db, admin, ...)``. Entity id comes from argument ``entity_arg``
    when given, otherwise from the returned object. Failures are never audited."""

    def decorate(fn: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
        sig = inspect.signature(fn)

        @functools.wraps(fn)
        async def wrapper(db: SupabaseHandler, admin: dict[str, Any], *args: Any, **kw: Any) -> Any:
            result = await fn(db, admin, *args, **kw)
            bound = sig.bind(db, admin, *args, **kw)
            entity = bound.arguments.get(entity_arg) if entity_arg else _entity_id(result)
            await write_audit(db, admin["id"], action, entity_type, entity)
            return result

        return wrapper

    return decorate


async def write_audit(
    db: SupabaseHandler,
    actor_id: Any,
    action: str,
    entity_type: str,
    entity_id: Any,
    details: dict[str, Any] | None = None,
) -> None:
    await db.execute(
        "insert into audit_log (actor_id, action, entity_type, entity_id, details) "
        "values ($1, $2, $3, $4, $5)",
        actor_id,
        action,
        entity_type,
        None if entity_id is None else str(entity_id),
        details,
    )
