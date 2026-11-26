"""App wiring: the health endpoint answers 200 (PHASES phase 0)."""


async def test_health_is_200(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
