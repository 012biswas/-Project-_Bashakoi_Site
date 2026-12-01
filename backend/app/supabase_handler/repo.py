from __future__ import annotations

from typing import Any

from app.supabase_handler.handler import SupabaseHandler, get_db_handler


class Repo:
    """Generic table repository. Full SQL helpers land in I0 implementation."""

    table: str
    pk: str = "id"
    columns: set[str] = set()

    def __init__(self, db: SupabaseHandler | None = None) -> None:
        self.db = db or get_db_handler()

    async def get(self, id: Any, c: Any = None) -> dict[str, Any] | None:
        raise NotImplementedError("I0: Repo.get")

    async def list(
        self,
        where: dict[str, Any] | None = None,
        order: str | None = None,
        limit: int = 50,
        c: Any = None,
    ) -> list[dict[str, Any]]:
        raise NotImplementedError("I0: Repo.list")

    async def insert(self, data: dict[str, Any], c: Any = None) -> dict[str, Any]:
        raise NotImplementedError("I0: Repo.insert")

    async def upsert(
        self, data: dict[str, Any], conflict: str, c: Any = None
    ) -> dict[str, Any]:
        raise NotImplementedError("I0: Repo.upsert")

    async def update(self, id: Any, data: dict[str, Any], c: Any = None) -> dict[str, Any]:
        raise NotImplementedError("I0: Repo.update")

    async def delete(self, id: Any, c: Any = None) -> None:
        raise NotImplementedError("I0: Repo.delete")
