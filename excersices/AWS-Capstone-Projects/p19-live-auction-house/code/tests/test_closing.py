"""Idempotent auction close, run through the scheduler interface (DESIGN.md section 9)."""

from __future__ import annotations

import threading
from datetime import timedelta

import pytest

from app.adapters.scheduler import InMemoryScheduler
from app.services.bid_events import place_bid_with_outbox as place_bid
from app.services.closing import close_auction
from app.services.errors import CloseTooEarly
from tests.helpers import auction_row, fixed_clock, outbox_count

MEERA = "bidder-fictional-meera"


def test_close_is_idempotent(session_factory, tracer, make_auction, now):
    auction_id = make_auction(duration_minutes=60)
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
              amount_minor=110_000, expected_version=0, clock=fixed_clock(now))
    end = now + timedelta(minutes=61)

    first = close_auction(session_factory, tracer, auction_id, end)
    second = close_auction(session_factory, tracer, auction_id, end)
    third = close_auction(session_factory, tracer, auction_id, end + timedelta(minutes=5))

    assert first.closed_now is True
    assert first.winner_id == MEERA
    assert first.winning_amount_minor == 110_000
    assert second.closed_now is False and third.closed_now is False
    assert second.winner_id == MEERA and third.winning_amount_minor == 110_000
    assert outbox_count(session_factory, "auction.closed") == 1
    assert auction_row(session_factory, auction_id).status == "closed"


def test_close_before_end_is_refused(session_factory, tracer, make_auction, now):
    auction_id = make_auction(duration_minutes=60)
    with pytest.raises(CloseTooEarly):
        close_auction(session_factory, tracer, auction_id, now)
    assert auction_row(session_factory, auction_id).status == "open"
    assert outbox_count(session_factory) == 0


def test_auction_without_bids_closes_with_no_winner(session_factory, tracer, make_auction, now):
    auction_id = make_auction(duration_minutes=60)
    result = close_auction(session_factory, tracer, auction_id, now + timedelta(minutes=61))
    assert result.closed_now is True
    assert result.winner_id is None
    assert result.winning_amount_minor is None  # the starting price is not a sale
    assert auction_row(session_factory, auction_id).winning_amount_minor is None


def test_concurrent_closes_publish_once(session_factory, tracer, make_auction, now):
    auction_id = make_auction(duration_minutes=60)
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
              amount_minor=110_000, expected_version=0, clock=fixed_clock(now))
    end = now + timedelta(minutes=61)
    barrier = threading.Barrier(3)
    results = []
    lock = threading.Lock()

    def run() -> None:
        barrier.wait()
        result = close_auction(session_factory, tracer, auction_id, end)
        with lock:
            results.append(result)

    threads = [threading.Thread(target=run) for _ in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)

    assert len(results) == 3
    assert sum(result.closed_now for result in results) == 1
    assert outbox_count(session_factory, "auction.closed") == 1


def test_scheduler_closes_due_auctions_once(session_factory, tracer, make_auction, now):
    first = make_auction(duration_minutes=60)
    second = make_auction(duration_minutes=120)
    scheduler = InMemoryScheduler(
        on_close=lambda auction_id, run_at: close_auction(session_factory, tracer, auction_id, run_at)
    )
    scheduler.schedule_close(first, now + timedelta(minutes=60))
    scheduler.schedule_close(second, now + timedelta(minutes=120))

    assert scheduler.run_due(now + timedelta(minutes=61)) == 1
    assert scheduler.run_due(now + timedelta(minutes=61)) == 0
    assert scheduler.run_due(now + timedelta(minutes=121)) == 1
    assert outbox_count(session_factory, "auction.closed") == 2
    assert auction_row(session_factory, second).status == "closed"


def test_duplicate_scheduled_job_does_not_double_publish(session_factory, tracer, make_auction, now):
    auction_id = make_auction(duration_minutes=60)
    scheduler = InMemoryScheduler(
        on_close=lambda aid, run_at: close_auction(session_factory, tracer, aid, run_at)
    )
    scheduler.schedule_close(auction_id, now + timedelta(minutes=60))
    scheduler.schedule_close(auction_id, now + timedelta(minutes=60))

    assert scheduler.run_due(now + timedelta(minutes=61)) == 2
    assert outbox_count(session_factory, "auction.closed") == 1
