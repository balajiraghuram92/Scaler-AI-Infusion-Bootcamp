"""HTTP webhook route: the signed raw body is the only proof of payment (docs/adr/ADR-005).

The route reads the exact bytes, checks the HMAC before any database work, and answers 200 for
paid, noop and duplicate. A missing secret answers 503 and changes nothing.
"""

from __future__ import annotations

import json
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.db.models import Order
from app.services.bidding import place_bid
from app.services.closing import close_auction
from app.services.orders import reserve_order
from app.services.webhooks import sign_webhook

SECRET = "whsec_fictional_test_only"
SENT_AT = 1_793_527_200  # 2026-11-01 10:00:00 UTC, the same instant as the NOW fixture
MEERA = "bidder-fictional-meera"
WEBHOOK = "/api/webhooks/payments"


def _client_and_order(settings, provider, tracer, now, make_auction, secret: str | None):
    from app.api.main import create_app
    from app.container import build_container

    container = build_container(
        settings.model_copy(update={"payment_webhook_secret": secret}),
        provider=provider,
        tracer=tracer,
        clock=lambda: now,
    )
    auction_id = make_auction(duration_minutes=60)
    place_bid(container.session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
              amount_minor=110_000, expected_version=0, clock=lambda: now)
    close_auction(container.session_factory, tracer, auction_id, now + timedelta(minutes=61))
    order = reserve_order(container.session_factory, auction_id, MEERA, "INR", now)
    return TestClient(create_app(container)), container, order


@pytest.fixture
def paid_route(settings, provider, tracer, now, make_auction):
    return _client_and_order(settings, provider, tracer, now, make_auction, SECRET)


def _body(order, *, event_id: str = "evt_1", amount_minor: int | None = None) -> bytes:
    return json.dumps(
        {
            "event_id": event_id,
            "type": "checkout.session.completed",
            "order_id": order.order_id,
            "idempotency_key": order.idempotency_key,
            "amount_minor": order.amount_minor if amount_minor is None else amount_minor,
            "currency": order.currency,
            "charge_id": "ch_fake_1",
            "sent_at": SENT_AT,
        },
        sort_keys=True,
    ).encode()


def _status(container, order_id: int) -> str:
    with container.session_factory() as session:
        return session.get(Order, order_id).status


def test_signed_webhook_marks_paid_then_replay_is_a_duplicate(paid_route):
    client, container, order = paid_route
    body = _body(order)
    headers = {"x-payment-signature": sign_webhook(body, SECRET)}

    first = client.post(WEBHOOK, content=body, headers=headers)
    second = client.post(WEBHOOK, content=body, headers=headers)

    assert first.status_code == 200 and first.json() == {"outcome": "paid"}
    assert second.status_code == 200 and second.json() == {"outcome": "duplicate"}
    assert _status(container, order.order_id) == "paid"


def test_bad_signature_is_refused_and_the_order_stays_pending(paid_route):
    client, container, order = paid_route
    response = client.post(WEBHOOK, content=_body(order), headers={"x-payment-signature": "00" * 32})
    assert response.status_code == 400
    assert response.json()["detail"] == "bad_signature"
    assert _status(container, order.order_id) == "pending"


def test_signed_but_mismatched_amount_is_refused(paid_route):
    client, container, order = paid_route
    body = _body(order, amount_minor=order.amount_minor + 100)
    response = client.post(WEBHOOK, content=body, headers={"x-payment-signature": sign_webhook(body, SECRET)})
    assert response.status_code == 400
    assert response.json()["detail"] == "does_not_match_order"
    assert _status(container, order.order_id) == "pending"


def test_missing_secret_answers_503_and_changes_nothing(settings, provider, tracer, now, make_auction):
    client, container, order = _client_and_order(settings, provider, tracer, now, make_auction, None)
    body = _body(order)
    response = client.post(WEBHOOK, content=body, headers={"x-payment-signature": sign_webhook(body, SECRET)})
    assert response.status_code == 503
    assert _status(container, order.order_id) == "pending"
