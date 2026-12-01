"""Privilege helpers: require(cap) + redact(). Implemented in I1."""

from __future__ import annotations

from typing import Any

from app.modules.privilege.schemas import Cap, Tier


def require(cap: Cap):  # noqa: ANN201 — FastAPI dependency factory in I1
    raise NotImplementedError("I1: require(cap) dependency")


def redact(kind: str, row: dict[str, Any], viewer: Any, tier: Tier) -> dict[str, Any]:
    raise NotImplementedError("I1: redact fields by visibility tier")
