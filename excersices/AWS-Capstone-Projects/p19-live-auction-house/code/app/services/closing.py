"""Close an auction. Idempotent.

The conditional UPDATE matches only an open auction whose end time has passed. Only the caller
whose UPDATE matched one row writes the auction.closed event, so repeated or concurrent calls
publish it once. See DESIGN.md section 9.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import case, null, select, update
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Auction
from app.observability.tracing import Tracer
from app.services.errors import AuctionNotFound, CloseTooEarly
from app.services.outbox import add_outbox_event


@dataclass(frozen=True)
class CloseResult:
    auction_id: int
    closed_now: bool  # True only for the call that changed the state
    winner_id: str | None
    winning_amount_minor: int | None


def close_auction(
    session_factory: sessionmaker[Session],
    tracer: Tracer,
    auction_id: int,
    now: datetime,
) -> CloseResult:
    with tracer.span("auction.close", auction_id=auction_id):
        with session_factory() as session:
            with session.begin():
                result = session.execute(
                    update(Auction)
                    .where(
                        Auction.id == auction_id,
                        Auction.status == "open",
                        Auction.ends_at <= now,
                    )
                    .values(
                        status="closed",
                        winner_id=Auction.highest_bidder_id,
                        # No bids means no winning amount. The starting price is not a sale.
                        winning_amount_minor=case(
                            (Auction.highest_bidder_id.is_(None), null()),
                            else_=Auction.current_price_minor,
                        ),
                        closed_at=now,
                    )
                    .execution_options(synchronize_session=False)
                )
                if result.rowcount == 1:
                    auction = session.get(Auction, auction_id, populate_existing=True)
                    add_outbox_event(
                        session,
                        aggregate_type="auction",
                        aggregate_id=str(auction_id),
                        event_type="auction.closed",
                        payload={
                            "auction_id": auction_id,
                            "winner_id": auction.winner_id,
                            "winning_amount_minor": auction.winning_amount_minor,
                        },
                        now=now,
                    )
                    return CloseResult(
                        auction_id=auction_id,
                        closed_now=True,
                        winner_id=auction.winner_id,
                        winning_amount_minor=auction.winning_amount_minor,
                    )
    return _explain_no_change(session_factory, auction_id)


def close_due_auctions(
    session_factory: sessionmaker[Session],
    tracer: Tracer,
    now: datetime,
) -> int:
    """Close every open auction whose end time has passed. Returns how many this call closed.

    The worker runs this on every tick. It reads the database, so closes still happen after a
    restart, when the in-memory scheduler has forgotten its jobs. Running it twice is harmless.
    """
    with session_factory() as session:
        due_ids = list(
            session.scalars(
                select(Auction.id)
                .where(Auction.status == "open", Auction.ends_at <= now)
                .order_by(Auction.id)
            )
        )
    closed = 0
    for auction_id in due_ids:
        if close_auction(session_factory, tracer, auction_id, now).closed_now:
            closed += 1
    return closed


def _explain_no_change(
    session_factory: sessionmaker[Session], auction_id: int
) -> CloseResult:
    with session_factory() as session:
        auction = session.get(Auction, auction_id)
    if auction is None:
        raise AuctionNotFound(str(auction_id))
    if auction.status == "closed":
        return CloseResult(
            auction_id=auction_id,
            closed_now=False,
            winner_id=auction.winner_id,
            winning_amount_minor=auction.winning_amount_minor,
        )
    raise CloseTooEarly(f"auction {auction_id} has not ended yet")
