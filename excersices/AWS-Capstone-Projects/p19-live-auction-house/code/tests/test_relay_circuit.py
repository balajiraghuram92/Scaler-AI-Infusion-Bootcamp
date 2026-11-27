"""Broker outage circuit: an outage counts against no row and sends nothing until it closes (ADR-007, amended 29 Nov).

Fake clock and fake broker only. The waits are the schedule in services/backoff.py: 1, 2, 4 ... 60 s.
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from sqlalchemy import select

from app.adapters.broker import BrokerOutage
from app.db.models import DeadLetter, OutboxEvent
from app.services.bid_events import place_bid_with_outbox as place_bid
from app.services.relay import OutboxRelay
from tests.helpers import fixed_clock, unpublished_count

BIDDER = "bidder-fictional-meera"


def _bid(session_factory, tracer, auction_id, now, index: int) -> None:
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=BIDDER,
              amount_minor=110_000 + index * 10_000, expected_version=index, clock=fixed_clock(now))


def _attempts(session_factory) -> list[int]:
    with session_factory() as session:
        return list(session.scalars(select(OutboxEvent.attempts).order_by(OutboxEvent.id)))


def test_an_outage_counts_against_no_row(session_factory, tracer, make_auction, now, broker, pubsub):
    auction_id = make_auction()
    for i in range(3):
        _bid(session_factory, tracer, auction_id, now, i)
    relay = OutboxRelay(session_factory, broker, pubsub, tracer, max_attempts=2)

    broker.fail_next = True
    with pytest.raises(BrokerOutage):
        relay.run_once(now)

    assert _attempts(session_factory) == [0, 0, 0]
    with session_factory() as session:
        assert session.scalars(select(DeadLetter)).all() == []
    assert unpublished_count(session_factory) == 3


def test_an_open_circuit_sends_nothing_until_it_closes(
    session_factory, tracer, make_auction, now, broker, pubsub
):
    auction_id = make_auction()
    for i in range(2):
        _bid(session_factory, tracer, auction_id, now, i)
    relay = OutboxRelay(session_factory, broker, pubsub, tracer)

    broker.fail_next = True
    with pytest.raises(BrokerOutage):
        relay.run_once(now)
    assert relay.circuit_open_until == now + timedelta(seconds=1)

    broker.fail_next = True  # armed again: it would be consumed if the relay touched the broker
    assert relay.run_once(now + timedelta(milliseconds=500)) == 0
    assert broker.fail_next is True, "no publish was attempted while the circuit is open"
    assert broker.messages == []

    broker.fail_next = False
    assert relay.run_once(now + timedelta(seconds=1)) == 2
    assert relay.circuit_open_until is None
    assert unpublished_count(session_factory) == 0


def test_repeated_outages_double_the_wait_and_a_success_resets_it(
    session_factory, tracer, make_auction, now, broker, pubsub
):
    auction_id = make_auction()
    _bid(session_factory, tracer, auction_id, now, 0)
    relay = OutboxRelay(session_factory, broker, pubsub, tracer)

    for moment in (now, now + timedelta(seconds=1), now + timedelta(seconds=3)):
        broker.fail_next = True
        with pytest.raises(BrokerOutage):
            relay.run_once(moment)
    assert relay.circuit_open_until == now + timedelta(seconds=7), "waits 1, 2, then 4 s"

    broker.fail_next = False
    assert relay.run_once(now + timedelta(seconds=7)) == 1
    _bid(session_factory, tracer, auction_id, now, 1)
    broker.fail_next = True
    with pytest.raises(BrokerOutage):
        relay.run_once(now + timedelta(seconds=8))
    assert relay.circuit_open_until == now + timedelta(seconds=9), "after a success the wait starts at 1 s again"


def test_long_outage_parks_nothing_and_the_backlog_goes_out_after_recovery(
    session_factory, tracer, make_auction, now, broker, pubsub
):
    auction_id = make_auction()
    for i in range(20):
        _bid(session_factory, tracer, auction_id, now, i)
    relay = OutboxRelay(session_factory, broker, pubsub, tracer, max_attempts=3)

    for _ in range(6):  # six outages: waits of 1, 2, 4, 8, 16, 32 s
        broker.fail_next = True
        with pytest.raises(BrokerOutage):
            relay.run_once(relay.circuit_open_until or now)

    assert _attempts(session_factory) == [0] * 20, "no row is charged for the broker's outage"
    with session_factory() as session:
        assert session.scalars(select(DeadLetter)).all() == []

    broker.fail_next = False
    assert relay.run_once(relay.circuit_open_until) == 20
    assert unpublished_count(session_factory) == 0
    assert len({m.message_id for m in broker.messages}) == 20
