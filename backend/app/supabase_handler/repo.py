from __future__ import annotations

from typing import Any

from app.core.errors import map_db_error
from app.supabase_handler.handler import SupabaseHandler, get_db_handler


class Repo:
    """Generic table repository. Subclass with ``table``, ``pk`` and ``columns``.

    Every method takes an optional connection ``c`` so callers can join a ``db.tx()``.
    Keys not in ``columns`` are silently dropped (column whitelist, SQL-injection safe).
    """

    table: str
    pk: str = "id"
    columns: frozenset[str] = frozenset()
    # Never ``*`` on tables with geography columns (asyncpg cannot decode them): list columns.
    select_cols: str = "*"

    def __init__(self, db: SupabaseHandler | None = None) -> None:
        self.db = db or get_db_handler()

    async def _fetch(self, c: Any, sql: str, *args: Any) -> list[dict[str, Any]]:
        try:
            if c is not None:
                return [dict(r) for r in await c.fetch(sql, *args)]
            return await self.db.fetch(sql, *args)
        except Exception as exc:
            raise map_db_error(exc) from exc

    async def _row(self, c: Any, sql: str, *args: Any) -> dict[str, Any] | None:
        rows = await self._fetch(c, sql, *args)
        return rows[0] if rows else None

    def _clean(self, data: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in data.items() if k in self.columns}

    async def get(self, id: Any, c: Any = None) -> dict[str, Any] | None:
        return await self._row(
            c, f"select {self.select_cols} from {self.table} where {self.pk} = $1", id
        )

    async def list(
        self,
        where: dict[str, Any] | None = None,
        order: str | None = None,
        limit: int = 50,
        c: Any = None,
    ) -> list[dict[str, Any]]:
        where = self._clean(where or {})
        clause = " and ".join(f"{k} = ${i + 1}" for i, k in enumerate(where))
        sql = f"select {self.select_cols} from {self.table}"
        if clause:
            sql += f" where {clause}"
        if order and order.split()[0] in self.columns | {self.pk}:
            sql += f" order by {order}"
        sql += f" limit {int(limit)}"
        return await self._fetch(c, sql, *where.values())

    async def insert(self, data: dict[str, Any], c: Any = None) -> dict[str, Any]:
        data = self._clean(data)
        cols = ", ".join(data)
        phs = ", ".join(f"${i + 1}" for i in range(len(data)))
        sql = f"insert into {self.table} ({cols}) values ({phs}) returning {self.select_cols}"
        row = await self._row(c, sql, *data.values())
        assert row is not None
        return row

    async def upsert(self, data: dict[str, Any], conflict: str, c: Any = None) -> dict[str, Any]:
        data = self._clean(data)
        cols = ", ".join(data)
        phs = ", ".join(f"${i + 1}" for i in range(len(data)))
        keys = {k.strip() for k in conflict.split(",")}
        sets = ", ".join(f"{k} = excluded.{k}" for k in data if k not in keys)
        action = f"do update set {sets}" if sets else "do nothing"
        sql = (
            f"insert into {self.table} ({cols}) values ({phs}) "
            f"on conflict ({conflict}) {action} returning {self.select_cols}"
        )
        row = await self._row(c, sql, *data.values())
        return row or {}  # `do nothing` returns no row

    async def update(self, id: Any, data: dict[str, Any], c: Any = None) -> dict[str, Any] | None:
        data = self._clean(data)
        if not data:
            return await self.get(id, c)
        sets = ", ".join(f"{k} = ${i + 2}" for i, k in enumerate(data))
        sql = f"update {self.table} set {sets} where {self.pk} = $1 returning {self.select_cols}"
        return await self._row(c, sql, id, *data.values())

    async def delete(self, id: Any, c: Any = None) -> None:
        await self._fetch(c, f"delete from {self.table} where {self.pk} = $1 returning 1", id)
