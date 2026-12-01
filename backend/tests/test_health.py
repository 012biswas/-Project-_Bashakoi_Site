from httpx import AsyncClient


async def test_health(client: AsyncClient) -> None:
    res = await client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


async def test_health_db_without_pool(client: AsyncClient) -> None:
    res = await client.get("/health/db")
    assert res.status_code == 200
    body = res.json()
    assert "database" in body
    assert body["database"] is False
