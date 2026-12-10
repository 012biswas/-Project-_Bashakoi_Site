from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from tests.test_env import apply_test_env

apply_test_env()

from app.main import create_app  # noqa: E402


@pytest.fixture
async def client() -> AsyncClient:
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
