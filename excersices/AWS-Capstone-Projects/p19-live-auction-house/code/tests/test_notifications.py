"""Notification consumer: each outbox event is notified once, even when the broker redelivers (docs/adr/ADR-005)."""

from __future__ import annotations

import pytest
from sqlalchemy import func, select

from app.adapters.broker import BrokerMessage
from app.db.models import ConsumedEvent
from app.services.bid_events import place_bid_with_outbox as place_bid
from app.services.notifications import MalformedMessage, NotificationConsumer
from app.services.relay import OutboxRelay
from tests.helpers import fixed_clock

MEERA = "bidder-fictional-meera"


def _consumed(session_factory) -> int:
    with session_factory() as session:
        return session.scalar(select(func.count()).select_from(ConsumedEvent)) or 0


def _relayed_bid(session_factory, tracer, make_auction, now, broker, pubsub) -> BrokerMessage:
    auction_id = make_auction()
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
              amount_minor=110_000, expected_version=0, clock=fixed_clock(now))
    OutboxRelay(session_factory, broker, pubsub, tracer).run_once(now)
    return broker.messages[-1]


def test_redelivery_after_success_is_a_duplicate(session_factory, tracer, make_auction, now, broker, pubsub):
    message = _relayed_bid(session_factory, tracer, make_auction, now, broker, pubsub)
    sent: list[dict] = []
    consumer = NotificationConsumer(session_factory, sent.append, fixed_clock(now))

    assert consumer.handle(message) == "handled"
    assert consumer.handle(message) == "duplicate"
    assert len(sent) == 1
    assert _consumed(session_factory) == 1


def test_failed_notification_rolls_back_so_the_redelivery_is_handled(
    session_factory, tracer, make_auction, now, broker, pubsub
):
    message = _relayed_bid(session_factory, tracer, make_auction, now, broker, pubsub)
    sent: list[dict] = []
    attempts = {"n": 0}

    def flaky_notify(envelope: dict) -> None:
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise RuntimeError("simulated push failure")
        sent.append(envelope)

    consumer = NotificationConsumer(session_factory, flaky_notify, fixed_clock(now))
    with pytest.raises(RuntimeError):
        consumer.handle(message)  # the caller nacks and the broker redelivers
    assert _consumed(session_factory) == 0, "the inbox row must roll back with the failed notification"

    assert consumer.handle(message) == "handled"
    assert len(sent) == 1
    assert _consumed(session_factory) == 1


def test_resend_after_a_lost_confirm_is_notified_once(
    session_factory, tracer, make_auction, now, broker, pubsub
):
    auction_id = make_auction()
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
              amount_minor=110_000, expected_version=0, clock=fixed_clock(now))
    relay = OutboxRelay(session_factory, broker, pubsub, tracer)
    broker.fail_confirm_next = True
    with pytest.raises(TimeoutError):
        relay.run_once(now)
    relay.run_once(now)  # the same event is sent a second time

    sent: list[dict] = []
    consumer = NotificationConsumer(session_factory, sent.append, fixed_clock(now))
    results = [consumer.handle(message) for message in broker.messages]

    assert results == ["handled", "duplicate"]
    assert len(sent) == 1


def test_malformed_message_is_refused_and_not_recorded(session_factory, now):
    consumer = NotificationConsumer(session_factory, lambda envelope: None, fixed_clock(now))
    good_body = {"event_id": 7, "event_type": "bid.placed", "data": {}}
    bad_cases = [
        BrokerMessage("bid.placed", "8", good_body),  # message_id does not match event_id
        BrokerMessage("bid.placed", "7", {**good_body, "event_id": "7"}),  # event_id must be an int
        BrokerMessage("unknown.event", "7", {**good_body, "event_type": "unknown.event"}),
        BrokerMessage("bid.placed", "7", {**good_body, "data": ["not", "an", "object"]}),
    ]
    for message in bad_cases:
        with pytest.raises(MalformedMessage):
            consumer.handle(message)
    assert _consumed(session_factory) == 0
