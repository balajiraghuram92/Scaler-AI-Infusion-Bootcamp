"""Place a bid: row lock, then clock, then one conditional UPDATE (compare-and-set).

Order of work inside one transaction (docs/adr/ADR-002, docs/adr/ADR-004):
1. SELECT ... FOR UPDATE on the auction row (on SQLite, BEGIN IMMEDIATE does this job).
2. Read the clock. This happens after the lock, so a bid that waited past the end time is judged
   at the moment of decision, not at the moment the request arrived.
3. The WHERE clause carries every rule: the version the bidder saw, status, end time, seller and
   minimum. The bid row and the outbox row are written in the same transaction.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import case, select, update
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.sql.dml import Update

from app.core.money import minimum_next_bid, require_positive_minor
from app.db.models import Auction, Bid
from app.observability.tracing import Tracer
from app.services.errors import BidRejected
from app.services.outbox import add_outbox_event


@dataclass(frozen=True)
class BidResult:
    auction_id: int
    version: int
    amount_minor: int


def place_bid(
    session_factory: sessionmaker[Session],
    tracer: Tracer,
    *,
    auction_id: int,
    bidder_id: str,
    amount_minor: int,
    expected_version: int,
    clock: Callable[[], datetime],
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
                    _compare_and_set(auction_id, bidder_id, amount_minor, expected_version, decided_at)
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
                    add_outbox_event(
                        session,
                        aggregate_type="auction",
                        aggregate_id=str(auction_id),
                        event_type="bid.placed",
                        payload={
                            "auction_id": auction_id,
                            "bidder_id": bidder_id,
                            "amount_minor": amount_minor,
                            "version": new_version,
                        },
                        now=decided_at,
                        traceparent=tracer.current_traceparent(),
                    )
    # A rejection is a business outcome, not a span error, so it is raised after the span closes.
    if not accepted:
        reason, minimum_minor = _explain_rejection(
            session_factory, auction_id, bidder_id, expected_version, amount_minor, decided_at
        )
        raise BidRejected(reason, minimum_minor=minimum_minor)
    return BidResult(auction_id=auction_id, version=new_version, amount_minor=amount_minor)


def _compare_and_set(
    auction_id: int, bidder_id: str, amount_minor: int, expected_version: int, now: datetime
) -> Update:
    minimum = case(
        (Auction.highest_bidder_id.is_(None), Auction.current_price_minor),
        else_=Auction.current_price_minor + Auction.min_increment_minor,
    )
    return (
        update(Auction)
        .where(
            Auction.id == auction_id,
            Auction.version == expected_version,
            Auction.status == "open",
            Auction.ends_at > now,
            Auction.seller_id != bidder_id,
            minimum <= amount_minor,
        )
        .values(
            current_price_minor=amount_minor,
            highest_bidder_id=bidder_id,
            version=Auction.version + 1,
        )
        .execution_options(synchronize_session=False)
    )


def _explain_rejection(
    session_factory: sessionmaker[Session],
    auction_id: int,
    bidder_id: str,
    expected_version: int,
    amount_minor: int,
    now: datetime,
) -> tuple[str, int | None]:
    """Runs only after the CAS matched no row. Reads a fresh snapshot to name the reason.

    Returns (reason, minimum_minor). The minimum is set only for below_minimum, so the 409 body
    can tell the bidder the smallest amount that would be accepted on this fresh view.
    """
    with session_factory() as session:
        auction = session.get(Auction, auction_id)
    if auction is None:
        return "not_found", None
    if auction.seller_id == bidder_id:
        return "own_auction", None
    if auction.status != "open":
        return "auction_closed", None
    if auction.ends_at <= now:
        return "auction_ended", None
    if auction.version != expected_version:
        return "stale_version", None
    minimum = minimum_next_bid(
        auction.current_price_minor,
        auction.min_increment_minor,
        has_bids=auction.highest_bidder_id is not None,
    )
    if amount_minor < minimum:
        return "below_minimum", minimum
    return "conflict", None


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
