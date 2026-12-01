from __future__ import annotations

from typing import Any


class Sql:
    """Collects WHERE clauses and auto-numbers $1,$2… parameters. Full impl in I4."""

    def __init__(self) -> None:
        self._clauses: list[str] = []
        self.params: list[Any] = []

    def add(self, clause: str, *vals: Any) -> Sql:
        # clause uses {} per value: add("monthly_rent >= {}", 20000)
        parts: list[str] = []
        idx = 0
        for ch in clause:
            if ch == "{" and idx < len(vals):
                self.params.append(vals[idx])
                parts.append(f"${len(self.params)}")
                idx += 1
                # skip matching }
                continue
            if ch == "}":
                continue
            parts.append(ch)
        self._clauses.append("".join(parts))
        return self

    def where(self) -> str:
        if not self._clauses:
            return ""
        return "WHERE " + " AND ".join(self._clauses)
