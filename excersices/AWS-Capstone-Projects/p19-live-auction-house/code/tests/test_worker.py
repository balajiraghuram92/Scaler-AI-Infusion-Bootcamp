"""Worker loop: one tick closes and publishes, and a failed tick does not stop the loop (DESIGN section 9).

Offline: SQLite file in tmp_path, in-memory broker and pub/sub, fake provider. No thread is started.
"""

from __future__ import annotations

import threading
from dataclasses import replace
from datetime import datetime, timedelta

from app.container import Container, build_container
from app.services.auctions import create_auction
from app.services.bid_events import place_bid_with_outbox as place_bid
from app.worker import TickResult, run_loop, run_tick
from tests.helpers import auction_row, fixed_clock, unpublished_count

MEERA = "bidder-fictional-meera"


def _container(settings, broker, pubsub, provider, tracer, tick_time: datetime) -> Container:
    return build_container(
        settings,
        provider=provider,
        broker=broker,
        pubsub=pubsub,
        tracer=tracer,
        clock=lambda: tick_time,  # the time each tick sees
    )


def _open_auction_with_bid(container: Container, tracer, now: datetime) -> int:
    auction_id = create_auction(
        container.session_factory,
        seller_id="seller-fictional-ada",
        title="Tick lot (fictional)",
        starting_price_minor=100_000,
        increment_minor=10_000,
        ends_at=now + timedelta(minutes=60),
        now=now,
    )
    place_bid(container.session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
              amount_minor=110_000, expected_version=0, clock=fixed_clock(now))
    return auction_id


def test_one_tick_closes_and_publishes(settings, now, broker, pubsub, provider, tracer):
    container = _container(settings, broker, pubsub, provider, tracer, now + timedelta(minutes=61))
    auction_id = _open_auction_with_bid(container, tracer, now)

    first = run_tick(container)
    second = run_tick(container)

    # The close runs before the relay, so the bid and the close leave the outbox in one tick.
    assert first == TickResult(closed=1, scheduled=0, published=2)
    assert second == TickResult(closed=0, scheduled=0, published=0)
    assert auction_row(container.session_factory, auction_id).status == "closed"
    assert [message.routing_key for message in broker.messages] == ["bid.placed", "auction.closed"]
    assert unpublished_count(container.session_factory) == 0


def test_loop_keeps_going_after_a_failed_tick(settings, now, broker, pubsub, provider, tracer):
    container = _container(settings, broker, pubsub, provider, tracer, now)  # no auction has ended yet
    _open_auction_with_bid(container, tracer, now)
    broker.fail_next = True  # the first tick's relay hits a broker outage

    stop = threading.Event()
    assert run_loop(container, stop, interval_seconds=0, max_ticks=1) == 1  # the first tick fails
    # The outage opens a 1 s circuit (services/relay_circuit.py). Fake clock: the second tick runs 2 s later.
    later = replace(container, clock=lambda: now + timedelta(seconds=2))
    assert run_loop(later, stop, interval_seconds=0, max_ticks=1) == 1
    assert len(broker.messages) == 1, "the second tick relays the row the first tick could not"
    assert unpublished_count(container.session_factory) == 0

    stop.set()
    assert run_loop(container, stop, interval_seconds=0) == 0, "a set stop event runs no tick"
