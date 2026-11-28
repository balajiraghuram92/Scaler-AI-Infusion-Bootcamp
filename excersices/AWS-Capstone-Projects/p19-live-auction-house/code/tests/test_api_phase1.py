"""Phase 1 API tests: health, create, read. These run app.api.routes alone (no container, bids or checkout).

The fixture builds a tiny FastAPI app with the Phase 1 router and a stand-in container, so these tests
run in a Phase 1 build. The full app is covered in tests/test_api.py.
"""

from __future__ import annotations

from datetime import timedelta
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

SELLER = "seller-fictional-ada"


class _NoScheduler:
    def schedule_close(self, auction_id: int, ends_at) -> None:  # Phase 5 port, a no-op here
        return None


@pytest.fixture
def client(settings, session_factory, now):
    from app.api.routes import router

    app = FastAPI()
    app.state.container = SimpleNamespace(
        settings=settings,
        session_factory=session_factory,
        clock=lambda: now,
        scheduler=_NoScheduler(),
    )
    app.include_router(router)
    return TestClient(app)


def _body(now, **extra):
    return {
        "title": "Brass desk lamp (fictional)",
        "starting_price_minor": 100_000,
        "ends_at": (now + timedelta(hours=1)).isoformat(),
        **extra,
    }


def test_health_is_ok(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": "ok"}


def test_create_requires_user_header(client, now):
    assert client.post("/api/auctions", json=_body(now)).status_code == 401


def test_create_then_get_returns_the_same_fields(client, now):
    created = client.post("/api/auctions", json=_body(now), headers={"X-User-Id": SELLER})
    assert created.status_code == 201
    fetched = client.get(f"/api/auctions/{created.json()['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == created.json()
    assert fetched.json()["seller_id"] == SELLER
    assert fetched.json()["status"] == "open"


def test_body_cannot_set_the_seller(client, now):
    response = client.post(
        "/api/auctions", json=_body(now, seller_id="someone-else"), headers={"X-User-Id": SELLER}
    )
    assert response.status_code == 201
    assert response.json()["seller_id"] == SELLER


def test_unknown_auction_is_404(client):
    assert client.get("/api/auctions/999999").status_code == 404
