"""Proof of payment: only a valid signed webhook that matches the order marks it paid (docs/adr/ADR-005)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import pytest
from sqlalchemy import func, select

from app.db.models import Order, WebhookEvent
from app.services.bidding import place_bid
from app.services.closing import close_auction
from app.services.orders import reserve_order
from app.services.webhooks import WebhookRejected, apply_paid_webhook, sign_webhook
from tests.helpers import outbox_count

MEERA = "bidder-fictional-meera"
SECRET = "whsec_fictional_test_only"
SENT_AT = 1_793_527_200  # 2026-11-01 10:00:00 UTC, the same instant as the NOW fixture


@pytest.fixture
def pending_order(session_factory, tracer, make_auction, now):
    auction_id = make_auction(duration_minutes=60)
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
              amount_minor=110_000, expected_version=0, clock=lambda: now)
    close_auction(session_factory, tracer, auction_id, now + timedelta(minutes=61))
    return reserve_order(session_factory, auction_id, MEERA, "USD", now)


def _body(order, event_id="evt_fictional_1", **overrides) -> bytes:
    event = {
        "event_id": event_id,
        "type": "checkout.session.completed",
        "order_id": order.order_id,
        "idempotency_key": order.idempotency_key,
        "amount_minor": order.amount_minor,
        "currency": order.currency,
        "charge_id": "ch_fictional_1",
        "sent_at": SENT_AT,
    }
    event.update(overrides)
    return json.dumps(event, sort_keys=True).encode("utf-8")


def _order_status(session_factory, order_id: int) -> str:
    with session_factory() as session:
        return session.get(Order, order_id).status


def _webhook_rows(session_factory) -> int:
    with session_factory() as session:
        return session.scalar(select(func.count()).select_from(WebhookEvent)) or 0


def test_valid_signed_webhook_marks_the_order_paid_once(session_factory, pending_order, now: datetime):
    body = _body(pending_order)

    result = apply_paid_webhook(session_factory, body, sign_webhook(body, SECRET), SECRET, now)

    assert result == "paid"
    assert _order_status(session_factory, pending_order.order_id) == "paid"
    assert outbox_count(session_factory, "order.paid") == 1
    assert _webhook_rows(session_factory) == 1


def test_replayed_event_changes_nothing(session_factory, pending_order, now: datetime):
    body = _body(pending_order)
    sig = sign_webhook(body, SECRET)
    apply_paid_webhook(session_factory, body, sig, SECRET, now)

    assert apply_paid_webhook(session_factory, body, sig, SECRET, now) == "duplicate"
    assert outbox_count(session_factory, "order.paid") == 1
    assert _webhook_rows(session_factory) == 1


def test_second_event_for_a_paid_order_is_a_noop(session_factory, pending_order, now: datetime):
    first = _body(pending_order, event_id="evt_fictional_1")
    second = _body(pending_order, event_id="evt_fictional_2")
    apply_paid_webhook(session_factory, first, sign_webhook(first, SECRET), SECRET, now)

    result = apply_paid_webhook(session_factory, second, sign_webhook(second, SECRET), SECRET, now)

    assert result == "noop"
    assert outbox_count(session_factory, "order.paid") == 1


@pytest.mark.parametrize("signature", [None, "", "not-hex-é", "0" * 64])
def test_missing_or_wrong_signature_is_refused_before_any_write(
    session_factory, pending_order, now: datetime, signature
):
    body = _body(pending_order)
    with pytest.raises(WebhookRejected) as exc:
        apply_paid_webhook(session_factory, body, signature, SECRET, now)
    assert exc.value.reason == "bad_signature"
    assert _order_status(session_factory, pending_order.order_id) == "pending"
    assert _webhook_rows(session_factory) == 0


def test_tampered_body_fails_the_signature_check(session_factory, pending_order, now: datetime):
    body = _body(pending_order)
    sig = sign_webhook(body, SECRET)
    tampered = body.replace(b'"amount_minor": 110000', b'"amount_minor": 1')
    assert tampered != body
    with pytest.raises(WebhookRejected) as exc:
        apply_paid_webhook(session_factory, tampered, sig, SECRET, now)
    assert exc.value.reason == "bad_signature"


@pytest.mark.parametrize(
    "override",
    [{"amount_minor": 100_000}, {"currency": "EUR"}, {"idempotency_key": "checkout-auction-999"}, {"order_id": 999}],
)
def test_signed_but_mismatched_event_does_not_mark_paid(
    session_factory, pending_order, now: datetime, override
):
    body = _body(pending_order, **override)
    with pytest.raises(WebhookRejected) as exc:
        apply_paid_webhook(session_factory, body, sign_webhook(body, SECRET), SECRET, now)
    assert exc.value.reason == "does_not_match_order"
    assert _order_status(session_factory, pending_order.order_id) == "pending"
    assert _webhook_rows(session_factory) == 0  # a mismatched event is not recorded as seen


def test_malformed_and_unexpected_events_are_refused(session_factory, pending_order, now: datetime):
    cases = [
        (b"{not json", "malformed"),
        (b"[1, 2]", "malformed"),
        (_body(pending_order, type="charge.refunded"), "unexpected_type"),
        (_body(pending_order, amount_minor=True), "malformed"),
    ]
    for body, reason in cases:
        with pytest.raises(WebhookRejected) as exc:
            apply_paid_webhook(session_factory, body, sign_webhook(body, SECRET), SECRET, now)
        assert exc.value.reason == reason


def test_missing_secret_fails_fast():
    with pytest.raises(ValueError):
        sign_webhook(b"{}", "")
