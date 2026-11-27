"""The bid row and its outbox row commit or roll back together (docs/adr/ADR-001)."""

from __future__ import annotations

import json

import pytest
from sqlalchemy import select

from app.db.models import OutboxEvent
from app.services.bid_events import place_bid_with_outbox as place_bid
from app.services.errors import BidRejected
from tests.helpers import auction_row, bid_count, fixed_clock, outbox_count

MEERA = "bidder-fictional-meera"


def test_bid_and_outbox_row_commit_together(session_factory, tracer, make_auction, now):
    auction_id = make_auction()
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
              amount_minor=110_000, expected_version=0, clock=fixed_clock(now))

    assert bid_count(session_factory, auction_id) == 1
    assert outbox_count(session_factory, "bid.placed") == 1

    with session_factory() as session:
        event = session.scalars(select(OutboxEvent)).one()
        assert event.aggregate_id == str(auction_id)
        assert json.loads(event.payload) == {
            "auction_id": auction_id,
            "bidder_id": MEERA,
            "amount_minor": 110_000,
            "version": 1,
        }
        assert event.published_at is None


def test_outbox_failure_rolls_back_bid(session_factory, tracer, make_auction, now, monkeypatch):
    auction_id = make_auction()

    def broken_outbox(*args, **kwargs):
        raise RuntimeError("simulated outbox insert failure")

    monkeypatch.setattr("app.services.bid_events.add_outbox_event", broken_outbox)
    with pytest.raises(RuntimeError, match="simulated outbox"):
        place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
                  amount_minor=110_000, expected_version=0, clock=fixed_clock(now))

    row = auction_row(session_factory, auction_id)
    assert row.version == 0, "version must not move when the transaction rolls back"
    assert row.current_price_minor == 100_000
    assert row.highest_bidder_id is None
    assert bid_count(session_factory, auction_id) == 0
    assert outbox_count(session_factory) == 0


def test_rejected_bid_writes_no_outbox_row(session_factory, tracer, make_auction, now):
    auction_id = make_auction()
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
              amount_minor=110_000, expected_version=0, clock=fixed_clock(now))
    with pytest.raises(BidRejected):
        place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
                  amount_minor=120_000, expected_version=0, clock=fixed_clock(now))
    assert outbox_count(session_factory, "bid.placed") == 1
