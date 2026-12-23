"""Promote an existing account to admin (signup can only create tenants and hosts).

Usage: uv run python scripts/make_admin.py user@example.com
"""

from __future__ import annotations

import sys
from typing import Any

from _boot import run


async def main(db: Any, email: str) -> None:
    uid = await db.fetchval("select id from auth.users where lower(email) = lower($1)", email)
    if uid is None:
        raise SystemExit(f"no account with email {email}")
    await db.execute("update users set role = 'admin' where id = $1", uid)
    print("promoted", email)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    run(main, sys.argv[1])
