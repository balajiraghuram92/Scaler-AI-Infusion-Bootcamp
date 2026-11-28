"""The bid rules as SQL and as reasons. Phase 2.

compare_and_set is one conditional UPDATE. Every rule sits in its WHERE clause (docs/adr/ADR-002).
explain_rejection runs only after the update matched no row, and names the reason on a fresh read.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import case, update
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.sql.dml import Update

from app.core.money import minimum_next_bid
from app.db.models import Auction


def compare_and_set(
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


def explain_rejection(
    session_factory: sessionmaker[Session],
    auction_id: int,
    bidder_id: str,
    expected_version: int,
    amount_minor: int,
    now: datetime,
) -> tuple[str, int | None]:
    """Runs only after the compare-and-set matched no row. Reads a fresh snapshot to name the reason.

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
