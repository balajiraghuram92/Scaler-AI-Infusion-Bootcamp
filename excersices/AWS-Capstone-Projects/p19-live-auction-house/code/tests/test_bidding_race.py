"""Bid rules and the two-thread race. Offline: SQLite file in tmp_path (see docs/adr/ADR-002).

Both racers read version 0 and bid with expected_version=0. The second amount (120_000) is valid
after the first (110_000) would have been, so the test proves the compare-and-set rejects the
stale view, not the minimum-bid check.

Limit: SQLite's BEGIN IMMEDIATE makes the second writer wait until the first commits. So this test
never reaches PostgreSQL's row-lock path (a blocked UPDATE re-checks its WHERE after the lock is
released). That is weaker than PostgreSQL. The live 50-thread PostgreSQL race is Phase 8
(DESIGN.md section 10, PHASES.md P8).
"""

from __future__ import annotations

import threading
from datetime import datetime, timedelta

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.services.bidding import place_bid
from app.services.errors import BidRejected
from tests.helpers import auction_row, bid_count, fixed_clock

ROUNDS = 200
MEERA = "bidder-fictional-meera"
KOFI = "bidder-fictional-kofi"


def _race_once(
    session_factory: sessionmaker[Session], tracer, auction_id: int, now: datetime
) -> dict[str, str]:
    barrier = threading.Barrier(2)
    outcomes: dict[str, str] = {}
    lock = threading.Lock()

    def bid(bidder: str, amount: int) -> None:
        barrier.wait()
        try:
            place_bid(
                session_factory,
                tracer,
                auction_id=auction_id,
                bidder_id=bidder,
                amount_minor=amount,
                expected_version=0,
                clock=fixed_clock(now),
            )
            outcome = "won"
        except BidRejected as exc:
            outcome = exc.reason
        except Exception as exc:  # any non-domain error fails the round below
            outcome = f"error:{type(exc).__name__}"
        with lock:
            outcomes[bidder] = outcome

    threads = [
        threading.Thread(target=bid, args=(MEERA, 110_000)),
        threading.Thread(target=bid, args=(KOFI, 120_000)),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    return outcomes


def test_exactly_one_winner_under_concurrent_bids(session_factory, tracer, make_auction, now):
    for round_no in range(ROUNDS):
        auction_id = make_auction(title=f"race {round_no} (fictional)")
        outcomes = _race_once(session_factory, tracer, auction_id, now)

        winners = [bidder for bidder, outcome in outcomes.items() if outcome == "won"]
        assert len(winners) == 1, f"round {round_no}: {outcomes}"
        loser = KOFI if winners[0] == MEERA else MEERA
        assert outcomes[loser] == "stale_version", f"round {round_no}: {outcomes}"

        row = auction_row(session_factory, auction_id)
        assert row.version == 1
        assert bid_count(session_factory, auction_id) == 1
        assert row.current_price_minor in (110_000, 120_000)
        assert row.highest_bidder_id == winners[0]


def test_three_equal_bids_at_once_give_exactly_one_winner(session_factory, tracer, make_auction, now):
    """Three simultaneous $110 bids from the same view: one is accepted, two are refused as stale."""
    auction_id = make_auction()
    barrier = threading.Barrier(3)
    outcomes: list[str] = []
    lock = threading.Lock()

    def bid(bidder: str) -> None:
        barrier.wait()
        try:
            place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=bidder,
                      amount_minor=110_000, expected_version=0, clock=fixed_clock(now))
            outcome = "won"
        except BidRejected as exc:
            outcome = exc.reason
        with lock:
            outcomes.append(outcome)

    threads = [threading.Thread(target=bid, args=(f"bidder-fictional-{n}",)) for n in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)

    assert sorted(outcomes) == ["stale_version", "stale_version", "won"]
    assert bid_count(session_factory, auction_id) == 1
    assert auction_row(session_factory, auction_id).current_price_minor == 110_000


def test_double_click_second_request_is_stale(session_factory, tracer, make_auction, now):
    auction_id = make_auction()
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
              amount_minor=110_000, expected_version=0, clock=fixed_clock(now))
    with pytest.raises(BidRejected) as exc:
        place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
                  amount_minor=110_000, expected_version=0, clock=fixed_clock(now))
    assert exc.value.reason == "stale_version"
    assert bid_count(session_factory, auction_id) == 1


def test_bid_after_end_is_rejected(session_factory, tracer, make_auction, now):
    auction_id = make_auction(duration_minutes=60)
    with pytest.raises(BidRejected) as exc:
        place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
                  amount_minor=110_000, expected_version=0, clock=fixed_clock(now + timedelta(minutes=61)))
    assert exc.value.reason == "auction_ended"
    assert bid_count(session_factory, auction_id) == 0


def test_seller_cannot_bid(session_factory, tracer, seeded_auctions, now):
    auction_id = seeded_auctions["lamp"]  # seller is seller-fictional-ada
    with pytest.raises(BidRejected) as exc:
        place_bid(session_factory, tracer, auction_id=auction_id, bidder_id="seller-fictional-ada",
                  amount_minor=110_000, expected_version=0, clock=fixed_clock(now))
    assert exc.value.reason == "own_auction"


def test_unknown_auction_is_not_found(session_factory, tracer, now):
    with pytest.raises(BidRejected) as exc:
        place_bid(session_factory, tracer, auction_id=999_999, bidder_id=MEERA,
                  amount_minor=110_000, expected_version=0, clock=fixed_clock(now))
    assert exc.value.reason == "not_found"


def test_minimum_boundary_is_exact(session_factory, tracer, make_auction, now):
    """The SQL minimum (CASE in services/bid_rules.py) must match minimum_next_bid in core/money.py."""
    auction_id = make_auction(starting_price_minor=100_000, increment_minor=10_000)
    with pytest.raises(BidRejected) as first_low:
        place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
                  amount_minor=99_999, expected_version=0, clock=fixed_clock(now))
    assert first_low.value.reason == "below_minimum"

    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
              amount_minor=100_000, expected_version=0, clock=fixed_clock(now))  # exactly the starting price

    with pytest.raises(BidRejected) as second_low:
        place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=KOFI,
                  amount_minor=109_999, expected_version=1, clock=fixed_clock(now))
    assert second_low.value.reason == "below_minimum"

    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=KOFI,
              amount_minor=110_000, expected_version=1, clock=fixed_clock(now))  # exactly current + increment
    assert auction_row(session_factory, auction_id).version == 2
