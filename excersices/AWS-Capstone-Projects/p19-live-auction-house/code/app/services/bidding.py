"""Place a bid: row lock, then clock, then one conditional UPDATE (compare-and-set).

Order of work inside one transaction (docs/adr/ADR-002, docs/adr/ADR-004):
1. SELECT ... FOR UPDATE on the auction row (on SQLite, BEGIN IMMEDIATE does this job).
2. Read the clock. This happens after the lock, so a bid that waited past the end time is judged
   at the moment of decision, not at the moment the request arrived.
3. The WHERE clause carries every rule (services/bid_rules.py). The bid row is written here. Side
   effects such as the outbox row come in through `on_accepted`, so this module imports no later
   phase. services/bid_events.py supplies the outbox hook.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.money import require_positive_minor
from app.db.models import Auction, Bid
from app.services.bid_rules import compare_and_set, explain_rejection
from app.services.errors import BidRejected


class SpanSource(Protocol):
    """Anything with span(name, **attrs): the Phase 7 tracer, or a no-op in Phase 2 tests."""

    def span(self, name: str, **attributes: object) -> AbstractContextManager[None]: ...


@dataclass(frozen=True)
class BidResult:
    auction_id: int
    bidder_id: str
    version: int
    amount_minor: int


# Runs inside the bid transaction, after the compare-and-set matched one row. Gets the decision time.
AcceptHook = Callable[[Session, BidResult, datetime], None]


def place_bid(
    session_factory: sessionmaker[Session],
    tracer: SpanSource,
    *,
    auction_id: int,
    bidder_id: str,
    amount_minor: int,
    expected_version: int,
    clock: Callable[[], datetime],
    on_accepted: AcceptHook | None = None,
) -> BidResult:
    require_positive_minor(amount_minor)
    new_version = expected_version + 1
    with tracer.span("bid.place", auction_id=auction_id):
        with session_factory() as session:
            with session.begin():
                session.execute(
                    select(Auction.id).where(Auction.id == auction_id).with_for_update()
                )  # step 1: the lock. Nothing below may run before this line.
                decided_at = clock()  # step 2: the clock, read while holding the lock
                result = session.execute(
                    compare_and_set(auction_id, bidder_id, amount_minor, expected_version, decided_at)
                )
                accepted = result.rowcount == 1
                if accepted:
                    session.add(
                        Bid(
                            auction_id=auction_id,
                            bidder_id=bidder_id,
                            amount_minor=amount_minor,
                            version=new_version,
                            created_at=decided_at,
                        )
                    )
                    if on_accepted is not None:
                        on_accepted(
                            session,
                            BidResult(auction_id, bidder_id, new_version, amount_minor),
                            decided_at,
                        )
    # A rejection is a business outcome, not a span error, so it is raised after the span closes.
    if not accepted:
        reason, minimum_minor = explain_rejection(
            session_factory, auction_id, bidder_id, expected_version, amount_minor, decided_at
        )
        raise BidRejected(reason, minimum_minor=minimum_minor)
    return BidResult(auction_id, bidder_id, new_version, amount_minor)


def list_bids(session_factory: sessionmaker[Session], auction_id: int) -> list[Bid]:
    """Bid history, newest first. Ties on created_at are broken by the higher id (later insert)."""
    with session_factory() as session:
        return list(
            session.scalars(
                select(Bid)
                .where(Bid.auction_id == auction_id)
                .order_by(Bid.created_at.desc(), Bid.id.desc())
            )
        )
