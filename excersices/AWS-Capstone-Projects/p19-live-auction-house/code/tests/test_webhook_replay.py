"""Replay protection on the payment webhook: a signed event is only accepted within 5 minutes of its sent_at.

Decided 28 Nov 2026 (DESIGN section 12): reference default, learner may change. The check runs after the
signature and before any database work, so a stale event writes nothing (docs/adr/ADR-005).
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import pytest
from sqlalchemy import func, select

from app.db.models import WebhookEvent
from app.services.bidding import place_bid
from app.services.closing import close_auction
from app.services.orders import reserve_order
from app.services.webhooks import REPLAY_TOLERANCE, WebhookRejected, apply_paid_webhook, sign_webhook

SECRET = "whsec_fictional_test_only"
MEERA = "bidder-fictional-meera"
SENT_AT = 1_793_527_200  # 2026-11-01 10:00:00 UTC, the NOW fixture


@pytest.fixture
def pending_order(session_factory, tracer, make_auction, now):
    auction_id = make_auction(duration_minutes=60)
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
              amount_minor=110_000, expected_version=0, clock=lambda: now)
    close_auction(session_factory, tracer, auction_id, now + timedelta(minutes=61))
    return reserve_order(session_factory, auction_id, MEERA, "USD", now)


def _body(order, sent_at: int) -> bytes:
    event = {
        "event_id": "evt_replay_1",
        "type": "checkout.session.completed",
        "order_id": order.order_id,
        "idempotency_key": order.idempotency_key,
        "amount_minor": order.amount_minor,
        "currency": order.currency,
        "charge_id": "ch_fictional_1",
        "sent_at": sent_at,
    }
    return json.dumps(event, sort_keys=True).encode("utf-8")


def _webhook_rows(session_factory) -> int:
    with session_factory() as session:
        return session.scalar(select(func.count()).select_from(WebhookEvent)) or 0


def test_tolerance_is_five_minutes():
    assert REPLAY_TOLERANCE == timedelta(minutes=5)


def test_event_exactly_five_minutes_old_is_accepted(session_factory, pending_order, now: datetime):
    body = _body(pending_order, SENT_AT)
    later = now + timedelta(minutes=5)
    assert apply_paid_webhook(session_factory, body, sign_webhook(body, SECRET), SECRET, later) == "paid"


def test_replay_after_five_minutes_is_refused_and_writes_nothing(session_factory, pending_order, now: datetime):
    body = _body(pending_order, SENT_AT)
    later = now + timedelta(minutes=5, seconds=1)
    with pytest.raises(WebhookRejected) as exc:
        apply_paid_webhook(session_factory, body, sign_webhook(body, SECRET), SECRET, later)
    assert exc.value.reason == "stale_timestamp"
    assert _webhook_rows(session_factory) == 0


def test_event_stamped_more_than_five_minutes_in_the_future_is_refused(session_factory, pending_order, now: datetime):
    body = _body(pending_order, SENT_AT + 301)  # 301 seconds ahead of the receiver's clock
    with pytest.raises(WebhookRejected) as exc:
        apply_paid_webhook(session_factory, body, sign_webhook(body, SECRET), SECRET, now)
    assert exc.value.reason == "future_timestamp"
    assert _webhook_rows(session_factory) == 0


def test_timestamp_is_checked_after_the_signature(session_factory, pending_order, now: datetime):
    body = _body(pending_order, SENT_AT)
    with pytest.raises(WebhookRejected) as exc:
        apply_paid_webhook(session_factory, body, "00" * 32, SECRET, now + timedelta(hours=1))
    assert exc.value.reason == "bad_signature"


def test_an_unreadable_timestamp_is_malformed(session_factory, pending_order, now: datetime):
    body = _body(pending_order, 10**20)  # far outside datetime's range
    with pytest.raises(WebhookRejected) as exc:
        apply_paid_webhook(session_factory, body, sign_webhook(body, SECRET), SECRET, now)
    assert exc.value.reason == "malformed"
