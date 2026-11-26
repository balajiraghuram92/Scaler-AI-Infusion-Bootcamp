"""Outbox relay: each row is published once, and a second run finds nothing new (docs/adr/ADR-001)."""

from __future__ import annotations

import pytest

from app.services.bidding import place_bid
from app.services.relay import OutboxRelay
from tests.helpers import unpublished_count

BIDDERS = ["bidder-fictional-meera", "bidder-fictional-kofi"]


def _place_five_bids(session_factory, tracer, auction_id, now) -> None:
    # Starting 100_000, increment 10_000. Each bid is at the minimum and uses the version just before it.
    for i in range(5):
        place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=BIDDERS[i % 2],
                  amount_minor=110_000 + i * 10_000, expected_version=i, now=now)


def test_relay_publishes_each_event_once_and_is_idempotent(
    session_factory, tracer, make_auction, now, broker, pubsub
):
    auction_id = make_auction()
    _place_five_bids(session_factory, tracer, auction_id, now)
    relay = OutboxRelay(session_factory, broker, pubsub, tracer)

    first = relay.run_once(now)
    second = relay.run_once(now)

    assert first == 5
    assert second == 0
    assert len(broker.messages) == 5
    assert len({message.message_id for message in broker.messages}) == 5
    assert all(message.routing_key == "bid.placed" for message in broker.messages)
    assert len(pubsub.published) == 5
    assert pubsub.published[0][0] == f"auction.{auction_id}"
    assert unpublished_count(session_factory) == 0


def test_broker_failure_leaves_rows_unpublished(
    session_factory, tracer, make_auction, now, broker, pubsub
):
    auction_id = make_auction()
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=BIDDERS[0],
              amount_minor=110_000, expected_version=0, now=now)
    relay = OutboxRelay(session_factory, broker, pubsub, tracer)

    broker.fail_next = True
    with pytest.raises(ConnectionError):
        relay.run_once(now)
    assert unpublished_count(session_factory) == 1
    assert broker.messages == []

    assert relay.run_once(now) == 1
    assert len(broker.messages) == 1
    assert unpublished_count(session_factory) == 0


def test_pubsub_receives_live_update_through_subscription(
    session_factory, tracer, make_auction, now, broker, pubsub
):
    auction_id = make_auction()
    received: list[dict] = []
    pubsub.subscribe(f"auction.{auction_id}", received.append)
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=BIDDERS[0],
              amount_minor=110_000, expected_version=0, now=now)

    OutboxRelay(session_factory, broker, pubsub, tracer).run_once(now)

    assert len(received) == 1
    assert received[0]["data"]["amount_minor"] == 110_000
    assert received[0]["event_type"] == "bid.placed"
