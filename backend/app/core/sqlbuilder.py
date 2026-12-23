"""Tiny SQL helper: collects clauses and auto-numbers $1, $2… parameters."""

from __future__ import annotations

from typing import Any


class Sql:
    """Build a WHERE clause. ``add("v.monthly_rent >= {}", 20000)`` binds one value per ``{}``."""

    def __init__(self) -> None:
        self._clauses: list[str] = []
        self.params: list[Any] = []

    def ph(self, value: Any) -> str:
        """Register a parameter and return its placeholder (``$n``)."""
        self.params.append(value)
        return f"${len(self.params)}"

    def add(self, clause: str, *vals: Any) -> Sql:
        parts = clause.split("{}")
        if len(parts) - 1 != len(vals):
            raise ValueError("number of {} placeholders must match number of values")
        out = parts[0]
        for part, val in zip(parts[1:], vals, strict=True):
            out += self.ph(val) + part
        self._clauses.append(out)
        return self

    def raw(self, clause: str) -> Sql:
        """Add a clause that binds no values."""
        self._clauses.append(clause)
        return self

    def where(self) -> str:
        return "WHERE " + " AND ".join(self._clauses) if self._clauses else ""


def point(lng_ph: str, lat_ph: str) -> str:
    """Geography point SQL. Longitude first (PostGIS gotcha)."""
    return f"ST_SetSRID(ST_MakePoint({lng_ph}, {lat_ph}), 4326)::geography"
