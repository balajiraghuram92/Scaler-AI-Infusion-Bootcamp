"""Outbox retry backoff with a fake clock: exponential, capped at 60 s, and a waiting row never blocks the rest.

Decided 28 Nov 2026 (DESIGN section 12): reference default, learner may change. Source: docs/adr/ADR-007.
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from sqlalchemy import select

from app.db.models import OutboxEvent
from app.services.backoff import CAP_SECONDS, retry_delay_seconds
from app.services.bid_events import place_bid_with_outbox as place_bid
from app.services.relay import OutboxRelay
from tests.helpers import fixed_clock

BIDDER = "bidder-fictional-meera"


@pytest.mark.parametrize(
    ("attempts", "seconds"),
    [(1, 1), (2, 2), (3, 4), (4, 8), (5, 16), (6, 32), (7, 60), (8, 60), (50, 60)],
)
def test_delay_doubles_and_stops_at_the_cap(attempts, seconds):
    assert retry_delay_seconds(attempts) == seconds
    assert seconds <= CAP_SECONDS


def test_zero_or_negative_attempts_have_no_delay():
    with pytest.raises(ValueError):
        retry_delay_seconds(0)


def test_fake_clock_walks_the_schedule_and_stops_at_the_cap(
    session_factory, tracer, make_auction, now, broker, pubsub
):
    auction_id = make_auction()
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=BIDDER,
              amount_minor=110_000, expected_version=0, clock=fixed_clock(now))
    relay = OutboxRelay(session_factory, broker, pubsub, tracer, max_attempts=10)
    with session_factory() as session:
        broker.reject_ids = {str(session.scalar(select(OutboxEvent.id)))}  # one row the broker refuses

    delays, moment = [], now
    for _ in range(7):
        assert relay.run_once(moment) == 0
        with session_factory() as session:
            due = session.scalar(select(OutboxEvent.next_attempt_at))
        delays.append(int((due - moment).total_seconds()))
        moment = due  # the fake clock jumps to the next moment the row is due
    assert delays == [1, 2, 4, 8, 16, 32, 60]


def test_a_row_in_backoff_does_not_block_the_rows_behind_it(
    session_factory, tracer, make_auction, now, broker, pubsub
):
    auction_id = make_auction()
    for i in range(2):
        place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=BIDDER,
                  amount_minor=110_000 + i * 10_000, expected_version=i, clock=fixed_clock(now))
    relay = OutboxRelay(session_factory, broker, pubsub, tracer)

    with session_factory() as session:
        first_id = session.scalar(select(OutboxEvent.id).order_by(OutboxEvent.id))
    broker.reject_ids = {str(first_id)}  # the first row is refused and waits 1 s
    assert relay.run_once(now) == 1, "the second row goes out in the same run"
    assert relay.run_once(now + timedelta(milliseconds=500)) == 0, "the first row is still waiting"
    broker.reject_ids.clear()
    assert relay.run_once(now + timedelta(seconds=1)) == 1, "the first row is due after its 1 s"
    assert len(broker.messages) == 2
