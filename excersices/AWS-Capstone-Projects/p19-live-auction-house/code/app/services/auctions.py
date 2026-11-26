"""Create and read auctions. The seller id always comes from the caller's authenticated identity."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from app.core.money import require_positive_minor
from app.db.models import Auction
from app.services.errors import AuctionNotFound


def create_auction(
    session_factory: sessionmaker[Session],
    *,
    seller_id: str,
    title: str,
    starting_price_minor: int,
    increment_minor: int,
    ends_at: datetime,
    now: datetime,
) -> int:
    require_positive_minor(starting_price_minor)
    require_positive_minor(increment_minor)
    if ends_at <= now:
        raise ValueError("ends_at must be in the future")
    with session_factory() as session, session.begin():
        auction = Auction(
            title=title,
            seller_id=seller_id,
            status="open",
            starting_price_minor=starting_price_minor,
            current_price_minor=starting_price_minor,
            min_increment_minor=increment_minor,
            highest_bidder_id=None,
            version=0,
            ends_at=ends_at,
        )
        session.add(auction)
        session.flush()
        return auction.id


def get_auction(session_factory: sessionmaker[Session], auction_id: int) -> Auction:
    with session_factory() as session:
        auction = session.get(Auction, auction_id)
    if auction is None:
        raise AuctionNotFound(str(auction_id))
    return auction
