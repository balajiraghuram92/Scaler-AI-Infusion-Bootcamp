"""HTTP layer with FastAPI TestClient. Offline: fake provider, SQLite file in tmp_path, fixed clock."""

from __future__ import annotations

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.api.main import create_app
from app.container import build_container
from app.services.closing import close_auction

SELLER = "seller-fictional-ada"
MEERA = "bidder-fictional-meera"
KOFI = "bidder-fictional-kofi"


@pytest.fixture
def api(settings, now, tracer, provider):
    container = build_container(settings, provider=provider, tracer=tracer, clock=lambda: now)
    return TestClient(create_app(container)), container


def _create_auction(client: TestClient, now) -> int:
    body = {
        "title": "Brass desk lamp (fictional)",
        "starting_price_minor": 100_000,
        "ends_at": (now + timedelta(minutes=60)).isoformat(),
    }
    response = client.post("/api/auctions", json=body, headers={"X-User-Id": SELLER})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_health_is_ok(api):
    client, _ = api
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_requires_user_header(api, now):
    client, _ = api
    body = {"title": "x", "starting_price_minor": 100, "ends_at": (now + timedelta(hours=1)).isoformat()}
    assert client.post("/api/auctions", json=body).status_code == 401


def test_bid_flow_and_reason_codes(api, now, tracer):
    client, _ = api
    auction_id = _create_auction(client, now)
    bid_url = f"/api/auctions/{auction_id}/bids"

    accepted = client.post(bid_url, json={"amount_minor": 110_000, "expected_version": 0},
                           headers={"X-User-Id": MEERA})
    assert accepted.status_code == 201
    assert accepted.json()["version"] == 1

    stale = client.post(bid_url, json={"amount_minor": 110_000, "expected_version": 0},
                        headers={"X-User-Id": KOFI})
    assert stale.status_code == 409
    assert stale.json()["detail"] == {"reason": "stale_version"}

    own = client.post(bid_url, json={"amount_minor": 120_000, "expected_version": 1},
                      headers={"X-User-Id": SELLER})
    assert own.status_code == 403
    assert own.json()["detail"] == {"reason": "own_auction"}

    missing = client.post("/api/auctions/999999/bids", json={"amount_minor": 1, "expected_version": 0},
                          headers={"X-User-Id": MEERA})
    assert missing.status_code == 404

    read = client.get(f"/api/auctions/{auction_id}")
    assert read.json()["current_price_minor"] == 110_000
    assert read.json()["highest_bidder_id"] == MEERA
    assert "bid.place" in tracer.names


def test_bidder_comes_from_header_not_body(api, now):
    client, _ = api
    auction_id = _create_auction(client, now)
    response = client.post(
        f"/api/auctions/{auction_id}/bids",
        json={"amount_minor": 110_000, "expected_version": 0, "bidder_id": "someone-else"},
        headers={"X-User-Id": MEERA},
    )
    assert response.status_code == 201
    assert client.get(f"/api/auctions/{auction_id}").json()["highest_bidder_id"] == MEERA


def test_zero_amount_is_rejected_by_schema(api, now):
    client, _ = api
    auction_id = _create_auction(client, now)
    response = client.post(f"/api/auctions/{auction_id}/bids", json={"amount_minor": 0, "expected_version": 0},
                           headers={"X-User-Id": MEERA})
    assert response.status_code == 422


def test_checkout_only_for_winner_and_charges_once(api, now, provider):
    client, container = api
    auction_id = _create_auction(client, now)
    client.post(f"/api/auctions/{auction_id}/bids", json={"amount_minor": 110_000, "expected_version": 0},
                headers={"X-User-Id": MEERA})
    close_auction(container.session_factory, container.tracer, auction_id, now + timedelta(minutes=61))
    url = f"/api/auctions/{auction_id}/checkout"

    assert client.post(url, headers={"X-User-Id": KOFI}).status_code == 403

    first = client.post(url, headers={"X-User-Id": MEERA})
    second = client.post(url, headers={"X-User-Id": MEERA})
    assert first.status_code == 200 and first.json()["provider_called"] is True
    assert second.status_code == 200 and second.json()["provider_called"] is False
    assert provider.charge_count == 1
