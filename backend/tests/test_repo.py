from typing import Any

from app.supabase_handler.repo import Repo


class FakeDb:
    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...]]] = []

    async def fetch(self, sql: str, *args: Any) -> list[dict[str, Any]]:
        self.calls.append((sql, args))
        return [{"id": 1}]


class Things(Repo):
    table = "things"
    columns = frozenset({"name", "size"})


async def test_insert_filters_unknown_columns() -> None:
    db = FakeDb()
    row = await Things(db).insert({"name": "a", "size": 2, "evil; drop table x": 1})  # type: ignore[arg-type]
    sql, args = db.calls[0]
    assert "evil" not in sql and args == ("a", 2) and row == {"id": 1}


async def test_update_builds_numbered_set_clause() -> None:
    db = FakeDb()
    await Things(db).update(7, {"name": "b", "size": 3})  # type: ignore[arg-type]
    sql, args = db.calls[0]
    assert "set name = $2, size = $3 where id = $1" in sql and args == (7, "b", 3)


async def test_upsert_excludes_conflict_key_from_update_set() -> None:
    db = FakeDb()
    await Things(db).upsert({"name": "a", "size": 1}, "name")  # type: ignore[arg-type]
    sql, _ = db.calls[0]
    assert "on conflict (name) do update set size = excluded.size" in sql


async def test_list_ignores_unknown_where_and_order() -> None:
    db = FakeDb()
    await Things(db).list({"name": "a", "nope": 1}, "evil desc", 5)  # type: ignore[arg-type]
    sql, args = db.calls[0]
    assert "nope" not in sql and "evil" not in sql and args == ("a",) and sql.endswith("limit 5")
