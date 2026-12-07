"""Hermetic environment for unit tests. Not used by the running app."""

from __future__ import annotations

import os

_TEST_ENV = {
    "DATABASE_URL": "",
    "SUPABASE_URL": "",
    "SUPABASE_SECRET_KEY": "",
    "CORS_ORIGINS": '["http://localhost:5173"]',
}


def apply_test_env() -> None:
    """Overwrite process env so Settings() does not read .env or CI secrets."""
    os.environ.update(_TEST_ENV)
