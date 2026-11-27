"""The bid deadline is judged after the row lock, not when the request arrived (docs/adr/ADR-004).

Offline, SQLite is the lock: a write transaction held open in the test thread makes place_bid block
at BEGIN IMMEDIATE, the same way a PostgreSQL FOR UPDATE would block. The clock is a fake that the
test moves while the bid is waiting. The clock must not be read until the lock is free.
"""

from __future__ import annotations

import threading
import time
from datetime import timedelta

import pytest
from sqlalchemy import select

from app.db.models import Auction
from app.services.bidding import place_bid
from app.services.errors import BidRejected
from tests.helpers import bid_count, fixed_clock

MEERA = "bidder-fictional-meera"


@pytest.mark.parametrize("offset_ms, accepted", [(-1, True), (0, False), (1, False)])
def test_clock_boundary_one_millisecond_before_at_and_after_the_end(
    session_factory, tracer, make_auction, now, offset_ms, accepted
):
    """ends_at is exclusive: a bid at exactly ends_at is already too late (the rule is ends_at > now)."""
    auction_id = make_auction(duration_minutes=60)
    decided_at = now + timedelta(minutes=60, milliseconds=offset_ms)

    if accepted:
        place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
                  amount_minor=110_000, expected_version=0, clock=fixed_clock(decided_at))
        assert bid_count(session_factory, auction_id) == 1
    else:
        with pytest.raises(BidRejected) as exc:
            place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
                      amount_minor=110_000, expected_version=0, clock=fixed_clock(decided_at))
        assert exc.value.reason == "auction_ended"
        assert bid_count(session_factory, auction_id) == 0


def _bid_while_lock_is_held(session_factory, tracer, auction_id, now, moved_to):
    """Start a bid, keep the lock for a moment, move the clock, then release. Return the outcome."""
    reads: list = []
    current = {"at": now}

    def clock():
        reads.append(current["at"])
        return current["at"]

    holder = session_factory()
    holder.execute(select(Auction.id).where(Auction.id == auction_id))  # BEGIN IMMEDIATE: lock held
    outcome: dict = {}

    def bid():
        try:
            place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
                      amount_minor=110_000, expected_version=0, clock=clock)
            outcome["result"] = "accepted"
        except BidRejected as exc:
            outcome["result"] = exc.reason

    thread = threading.Thread(target=bid)
    thread.start()
    time.sleep(0.3)  # the bid is now waiting for the lock
    assert thread.is_alive(), "the bid should be blocked on the lock"
    assert reads == [], "the clock must not be read before the lock is held"

    current["at"] = moved_to  # time passes while the bid waits
    holder.commit()
    holder.close()
    thread.join(timeout=30)
    assert not thread.is_alive()
    return outcome, reads


def test_bid_that_waits_past_the_end_time_is_rejected(session_factory, tracer, make_auction, now):
    auction_id = make_auction(duration_minutes=60)
    late = now + timedelta(minutes=61)

    outcome, reads = _bid_while_lock_is_held(session_factory, tracer, auction_id, now, late)

    assert outcome == {"result": "auction_ended"}
    assert reads == [late], "exactly one clock read, after the lock, and it is the decision time"
    assert bid_count(session_factory, auction_id) == 0


def test_bid_that_waits_but_is_still_in_time_is_accepted(session_factory, tracer, make_auction, now):
    auction_id = make_auction(duration_minutes=60)
    still_open = now + timedelta(minutes=59)

    outcome, reads = _bid_while_lock_is_held(session_factory, tracer, auction_id, now, still_open)

    assert outcome == {"result": "accepted"}
    assert reads == [still_open]
    assert bid_count(session_factory, auction_id) == 1
