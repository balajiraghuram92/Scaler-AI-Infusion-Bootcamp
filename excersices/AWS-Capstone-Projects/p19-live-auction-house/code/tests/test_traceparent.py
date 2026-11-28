"""Trace context travels with the bid: bid span -> outbox row -> relay header (docs/adr/ADR-005)."""

from __future__ import annotations

import pytest
from sqlalchemy import select

from app.db.models import OutboxEvent
from app.observability.traceparent import format_traceparent, parse_traceparent
from app.observability.tracing import ListTracer, NoopTracer
from app.services.bid_events import place_bid_with_outbox as place_bid
from app.services.relay import OutboxRelay

MEERA = "bidder-fictional-meera"
TRACE = "4bf92f3577b34da6a3ce929d0e0e4736"
SPAN = "00f067aa0ba902b7"


def test_parse_accepts_w3c_and_rejects_bad_values():
    assert parse_traceparent(f"00-{TRACE}-{SPAN}-01") == (TRACE, SPAN)
    for bad in (None, 42, "", "00-XYZ-" + SPAN + "-01", f"01-{TRACE}-{SPAN}-01",
                f"00-{'0' * 32}-{SPAN}-01", f"00-{TRACE}-{'0' * 16}-01"):
        assert parse_traceparent(bad) is None


def test_format_refuses_bad_ids():
    assert format_traceparent(TRACE, SPAN) == f"00-{TRACE}-{SPAN}-01"
    with pytest.raises(ValueError):
        format_traceparent("short", SPAN)


def test_nested_spans_share_a_trace_id_and_differ_in_span_id():
    tracer = ListTracer()
    assert tracer.current_traceparent() is None
    with tracer.span("outer"):
        outer = tracer.current_traceparent()
        with tracer.span("inner"):
            inner = tracer.current_traceparent()
    assert parse_traceparent(outer) and parse_traceparent(inner)
    assert outer[3:35] == inner[3:35]
    assert outer != inner


def test_noop_tracer_has_no_context():
    assert NoopTracer().current_traceparent() is None


def test_bid_event_carries_context_to_the_broker_header(
    session_factory, tracer, make_auction, now, broker, pubsub
):
    auction_id = make_auction()
    place_bid(session_factory, tracer, auction_id=auction_id, bidder_id=MEERA,
              amount_minor=110_000, expected_version=0, clock=lambda: now)
    with session_factory() as session:
        stored = session.scalars(select(OutboxEvent)).one().traceparent
    assert parse_traceparent(stored) is not None

    OutboxRelay(session_factory, broker, pubsub, tracer).run_once(now)

    assert broker.messages[0].headers == {"traceparent": stored}


def test_bid_without_tracing_stores_no_context(session_factory, make_auction, now, broker, pubsub):
    auction_id = make_auction()
    place_bid(session_factory, NoopTracer(), auction_id=auction_id, bidder_id=MEERA,
              amount_minor=110_000, expected_version=0, clock=lambda: now)
    OutboxRelay(session_factory, broker, pubsub, NoopTracer()).run_once(now)
    assert broker.messages[0].headers == {}
