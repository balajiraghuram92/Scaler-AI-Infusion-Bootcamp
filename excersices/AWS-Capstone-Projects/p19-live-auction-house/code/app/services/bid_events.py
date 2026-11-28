"""Bid writes plus their outbox row (Phase 3 and Phase 7 wiring).

bidding.place_bid stays free of later-phase imports. This module supplies the on_accepted hook that
writes the bid.placed outbox row in the same transaction, with the traceparent of the bid.place span
(docs/adr/ADR-001, docs/adr/ADR-005). Callers that need outbox rows import place_bid_with_outbox.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from app.observability.tracing import Tracer
from app.services.bidding import AcceptHook, BidResult, place_bid
from app.services.outbox import add_outbox_event


def bid_placed_hook(tracer: Tracer) -> AcceptHook:
    def write_outbox(session: Session, result: BidResult, decided_at: datetime) -> None:
        add_outbox_event(
            session,
            aggregate_type="auction",
            aggregate_id=str(result.auction_id),
            event_type="bid.placed",
            payload={
                "auction_id": result.auction_id,
                "bidder_id": result.bidder_id,
                "amount_minor": result.amount_minor,
                "version": result.version,
            },
            now=decided_at,
            traceparent=tracer.current_traceparent(),
        )

    return write_outbox


def place_bid_with_outbox(
    session_factory: sessionmaker[Session],
    tracer: Tracer,
    *,
    auction_id: int,
    bidder_id: str,
    amount_minor: int,
    expected_version: int,
    clock: Callable[[], datetime],
) -> BidResult:
    return place_bid(
        session_factory,
        tracer,
        auction_id=auction_id,
        bidder_id=bidder_id,
        amount_minor=amount_minor,
        expected_version=expected_version,
        clock=clock,
        on_accepted=bid_placed_hook(tracer),
    )
