"""Winner checkout: one provider charge per auction, however many times it is requested (ADR-003)."""

from __future__ import annotations

import threading
from datetime import datetime, timedelta

import pytest

from app.services.bid_events import place_bid_with_outbox as place_bid
from app.services.checkout import checkout_winner
from app.services.closing import close_auction
from app.services.errors import CheckoutDenied, PaymentFailed
from tests.helpers import fixed_clock, orders_for, outbox_count

MEERA = "bidder-fictional-meera"  # winner of the closed auction below
KOFI = "bidder-fictional-kofi"
CURRENCY = "INR"


@pytest.fixture
def closed_auction(session_factory, tracer, make_auction, now) -> int:
    auction_id = make_auction(duration_minutes=60)
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
              amount_minor=110_000, expected_version=0, clock=fixed_clock(now))
    close_auction(session_factory, tracer, auction_id, now + timedelta(minutes=61))
    return auction_id


def _checkout(session_factory, provider, tracer, auction_id: int, user_id: str, when: datetime):
    return checkout_winner(
        session_factory, provider, tracer,
        auction_id=auction_id, user_id=user_id, currency=CURRENCY, now=when,
    )


def test_repeated_checkout_does_not_double_charge(session_factory, provider, tracer, closed_auction, now):
    first = _checkout(session_factory, provider, tracer, closed_auction, MEERA, now)
    second = _checkout(session_factory, provider, tracer, closed_auction, MEERA, now)
    third = _checkout(session_factory, provider, tracer, closed_auction, MEERA, now)

    assert first.provider_called is True
    assert first.status == "paid"
    assert first.amount_minor == 110_000
    assert second.provider_called is False and third.provider_called is False
    assert second.provider_charge_id == first.provider_charge_id
    assert provider.charge_count == 1
    assert provider.calls == 1, "later requests must not reach the provider at all"
    assert len(orders_for(session_factory, closed_auction)) == 1
    assert outbox_count(session_factory, "order.paid") == 1


def test_idempotency_key_is_server_derived(session_factory, provider, tracer, closed_auction, now):
    _checkout(session_factory, provider, tracer, closed_auction, MEERA, now)
    order = orders_for(session_factory, closed_auction)[0]
    assert order.idempotency_key == f"checkout-auction-{closed_auction}"
    assert list(provider.charges) == [order.idempotency_key]


def test_retry_after_lost_response_reuses_charge(session_factory, provider, tracer, closed_auction, now):
    provider.fail_after_charge_next = True  # charged, but the caller sees an error
    with pytest.raises(PaymentFailed):
        _checkout(session_factory, provider, tracer, closed_auction, MEERA, now)

    pending = orders_for(session_factory, closed_auction)[0]
    assert pending.status == "pending"
    assert provider.charge_count == 1

    retried = _checkout(session_factory, provider, tracer, closed_auction, MEERA, now)
    assert retried.status == "paid"
    assert retried.provider_called is True
    assert provider.charge_count == 1, "same idempotency key must return the same charge"
    assert provider.calls == 2
    assert outbox_count(session_factory, "order.paid") == 1


def test_provider_failure_keeps_order_pending(session_factory, provider, tracer, closed_auction, now):
    provider.fail_next = True
    with pytest.raises(PaymentFailed):
        _checkout(session_factory, provider, tracer, closed_auction, MEERA, now)
    assert orders_for(session_factory, closed_auction)[0].status == "pending"
    assert provider.charge_count == 0

    result = _checkout(session_factory, provider, tracer, closed_auction, MEERA, now)
    assert result.status == "paid"
    assert provider.charge_count == 1


def test_non_winner_cannot_checkout(session_factory, provider, tracer, closed_auction, now):
    with pytest.raises(CheckoutDenied):
        _checkout(session_factory, provider, tracer, closed_auction, KOFI, now)
    assert provider.calls == 0
    assert orders_for(session_factory, closed_auction) == []


def test_checkout_before_close_is_denied(session_factory, provider, tracer, make_auction, now):
    auction_id = make_auction(duration_minutes=60)
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
              amount_minor=110_000, expected_version=0, clock=fixed_clock(now))
    with pytest.raises(CheckoutDenied):
        _checkout(session_factory, provider, tracer, auction_id, MEERA, now)
    assert provider.calls == 0


def test_concurrent_checkouts_charge_once(session_factory, provider, tracer, closed_auction, now):
    barrier = threading.Barrier(2)
    errors: list[BaseException] = []
    statuses: list[str] = []
    lock = threading.Lock()

    def run() -> None:
        barrier.wait()
        try:
            result = _checkout(session_factory, provider, tracer, closed_auction, MEERA, now)
            with lock:
                statuses.append(result.status)
        except BaseException as exc:  # collected and asserted below
            with lock:
                errors.append(exc)

    threads = [threading.Thread(target=run) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)

    assert errors == []
    assert statuses == ["paid", "paid"]
    assert provider.charge_count == 1
    assert len(orders_for(session_factory, closed_auction)) == 1
