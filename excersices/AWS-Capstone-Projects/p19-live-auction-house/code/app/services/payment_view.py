"""Role-based payment view for one auction (site Part 7: least information to each role).

- winner: status and amount, and whether they can still pay.
- seller: status only ("awaiting_payment" or "paid"), never the amount or the buyer's details.
- anyone else: {"role": "none"} and nothing more.
Read-only. The order is created and paid by services/checkout.py and services/webhooks.py.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Auction, Order
from app.services.errors import AuctionNotFound


def payment_view(session_factory: sessionmaker[Session], auction_id: int, user_id: str) -> dict[str, object]:
    with session_factory() as session:
        auction = session.get(Auction, auction_id)
        if auction is None:
            raise AuctionNotFound(str(auction_id))
        order = session.scalar(select(Order).where(Order.auction_id == auction_id))

    if auction.winner_id is not None and user_id == auction.winner_id:
        status = order.status if order is not None else "not_started"
        return {
            "role": "winner",
            "status": status,
            "amount_minor": auction.winning_amount_minor,
            "can_pay": status != "paid",
        }
    if user_id == auction.seller_id:
        paid = order is not None and order.status == "paid"
        return {"role": "seller", "status": "paid" if paid else "awaiting_payment"}
    return {"role": "none"}
