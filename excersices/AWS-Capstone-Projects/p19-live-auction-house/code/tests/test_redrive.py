"""Re-drive: parked rows return to the outbox and publish once the cause is fixed (ADR-007, amended 29 Nov).

Fake clock and fake broker. A poison row is one the broker refuses (MessageRejected).
"""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select

from app.db.models import DeadLetter, OutboxEvent
from app.services.bid_events import place_bid_with_outbox as place_bid
from app.services.redrive import redrive_dead_letters
from app.services.relay import OutboxRelay
from tests.helpers import fixed_clock, unpublished_count

BIDDER = "bidder-fictional-meera"


def _bids(session_factory, tracer, auction_id, now, count: int) -> None:
    for i in range(count):
        place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=BIDDER,
                  amount_minor=110_000 + i * 10_000, expected_version=i, clock=fixed_clock(now))


def _event_ids(session_factory) -> list[int]:
    with session_factory() as session:
        return list(session.scalars(select(OutboxEvent.id).order_by(OutboxEvent.id)))


def _parked_ids(session_factory) -> list[int]:
    with session_factory() as session:
        return list(session.scalars(select(DeadLetter.outbox_event_id).order_by(DeadLetter.outbox_event_id)))


def test_redrive_moves_a_parked_row_back_and_the_relay_publishes_it_once(
    session_factory, tracer, make_auction, now, broker, pubsub
):
    _bids(session_factory, tracer, make_auction(), now, 3)
    ids = _event_ids(session_factory)
    broker.reject_ids = {str(ids[0])}
    relay = OutboxRelay(session_factory, broker, pubsub, tracer, max_attempts=2)

    assert relay.run_once(now) == 2  # the two healthy rows go out
    assert relay.run_once(now + timedelta(seconds=1)) == 0  # second refusal parks the poison row
    assert _parked_ids(session_factory) == [ids[0]]

    broker.reject_ids.clear()  # the cause is fixed
    assert redrive_dead_letters(session_factory) == 1
    assert _parked_ids(session_factory) == []
    with session_factory() as session:
        row = session.get(OutboxEvent, ids[0])
        assert (row.attempts, row.dead_lettered_at, row.next_attempt_at) == (0, None, None)

    assert relay.run_once(now + timedelta(seconds=1)) == 1
    assert [m.message_id for m in broker.messages].count(str(ids[0])) == 1
    assert unpublished_count(session_factory) == 0


def test_a_row_that_is_still_refused_parks_again(
    session_factory, tracer, make_auction, now, broker, pubsub
):
    _bids(session_factory, tracer, make_auction(), now, 1)
    row_id = _event_ids(session_factory)[0]
    broker.reject_ids = {str(row_id)}
    relay = OutboxRelay(session_factory, broker, pubsub, tracer, max_attempts=1)

    assert relay.run_once(now) == 0
    assert _parked_ids(session_factory) == [row_id]

    assert redrive_dead_letters(session_factory) == 1  # still refused, so it goes straight back to parked
    assert relay.run_once(now) == 0
    assert _parked_ids(session_factory) == [row_id], "parked once more, with no duplicate-key error"
    with session_factory() as session:
        assert session.get(OutboxEvent, row_id).attempts == 1


def test_redrive_can_pick_rows_by_id(session_factory, tracer, make_auction, now, broker, pubsub):
    _bids(session_factory, tracer, make_auction(), now, 2)
    first, second = _event_ids(session_factory)
    broker.reject_ids = {str(first), str(second)}
    relay = OutboxRelay(session_factory, broker, pubsub, tracer, max_attempts=1)
    relay.run_once(now)
    assert _parked_ids(session_factory) == [first, second]

    broker.reject_ids.clear()
    assert redrive_dead_letters(session_factory, event_ids=[]) == 0
    assert redrive_dead_letters(session_factory, event_ids=[second]) == 1
    assert _parked_ids(session_factory) == [first]
