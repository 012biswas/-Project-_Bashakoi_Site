"""Shared bootstrap for CLI scripts: make ``app`` importable and run an async main."""

from __future__ import annotations

import asyncio
import sys
from collections.abc import Awaitable, Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def run(main: Callable[..., Awaitable[None]], *args: object) -> None:
    async def _go() -> None:
        from app.supabase_handler.handler import get_db_handler

        db = get_db_handler()
        await db.start()
        try:
            await main(db, *args)
        finally:
            await db.stop()

    asyncio.run(_go())
