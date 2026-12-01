"""Background jobs (APScheduler). Populate JOBS in later increments."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

# (callable, trigger) — one line each; filled in I7–I11
JOBS: list[tuple[Callable[..., Any], Any]] = []


def start_scheduler() -> None:
    """Start AsyncIOScheduler with JOBS. Stub until jobs are registered."""
    return None


def stop_scheduler() -> None:
    return None
