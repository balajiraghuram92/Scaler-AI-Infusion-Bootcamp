"""Place a bid with one conditional UPDATE (compare-and-set).

The WHERE clause carries every rule: the version the bidder saw, status, end time, seller and
minimum. Two bids that saw the same version cannot both match. The bid row and the outbox row are
written in the same transaction as the update. See docs/adr/ADR-002 and ADR-001.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import case, update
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
    now: datetime,
) -> BidResult:
    require_positive_minor(amount_minor)
    new_version = expected_version + 1
    with tracer.span("bid.place", auction_id=auction_id):
        with session_factory() as session:
            with session.begin():
                result = session.execute(
                    _compare_and_set(auction_id, bidder_id, amount_minor, expected_version, now)
                )
                accepted = result.rowcount == 1
                if accepted:
                    session.add(
                        Bid(
                            auction_id=auction_id,
                            bidder_id=bidder_id,
                            amount_minor=amount_minor,
                            version=new_version,
                            created_at=now,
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
                        now=now,
                    )
        if not accepted:
            reason = _explain_rejection(
                session_factory, auction_id, bidder_id, expected_version, amount_minor, now
            )
            raise BidRejected(reason)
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
) -> str:
    """Runs only after the CAS matched no row. Reads a fresh snapshot to name the reason."""
    with session_factory() as session:
        auction = session.get(Auction, auction_id)
    if auction is None:
        return "not_found"
    if auction.seller_id == bidder_id:
        return "own_auction"
    if auction.status != "open":
        return "auction_closed"
    if auction.ends_at <= now:
        return "auction_ended"
    if auction.version != expected_version:
        return "stale_version"
    minimum = minimum_next_bid(
        auction.current_price_minor,
        auction.min_increment_minor,
        has_bids=auction.highest_bidder_id is not None,
    )
    if amount_minor < minimum:
        return "below_minimum"
    return "conflict"
