"""Order rows for checkout. Each function is one short transaction, and none calls the provider.

reserve_order creates the pending order (unique auction_id and idempotency_key). mark_order_paid
moves it to paid and writes order.paid to the outbox in the same transaction.
See docs/adr/ADR-003-payment-idempotency-key.md and services/checkout.py.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Auction, Order
from app.services.errors import AuctionNotFound, CheckoutDenied
from app.services.outbox import add_outbox_event


@dataclass(frozen=True)
class ReservedOrder:
    order_id: int
    idempotency_key: str
    amount_minor: int
    currency: str
    status: str
    provider_charge_id: str | None


def reserve_order(
    session_factory: sessionmaker[Session],
    auction_id: int,
    user_id: str,
    currency: str,
    now: datetime,
) -> ReservedOrder:
    try:
        with session_factory() as session, session.begin():
            return _reserve_in(session, auction_id, user_id, currency, now)
    except IntegrityError:
        # Another request inserted the order first (unique auction_id). Read it back.
        with session_factory() as session:
            order = session.scalar(select(Order).where(Order.auction_id == auction_id))
        if order is None:
            raise
        return _as_reserved(order)


def _reserve_in(
    session: Session, auction_id: int, user_id: str, currency: str, now: datetime
) -> ReservedOrder:
    auction = session.get(Auction, auction_id)
    if auction is None:
        raise AuctionNotFound(str(auction_id))
    if auction.status != "closed" or auction.winner_id != user_id:
        raise CheckoutDenied("only the winner of a closed auction can check out")
    order = session.scalar(select(Order).where(Order.auction_id == auction_id))
    if order is None:
        order = Order(
            auction_id=auction_id,
            buyer_id=user_id,
            amount_minor=auction.winning_amount_minor,
            currency=currency,
            status="pending",
            idempotency_key=f"checkout-auction-{auction_id}",  # server-derived, never from the client
            created_at=now,
        )
        session.add(order)
        session.flush()
    return _as_reserved(order)


def mark_order_paid(
    session_factory: sessionmaker[Session], order_id: int, charge_id: str, now: datetime
) -> None:
    with session_factory() as session, session.begin():
        result = session.execute(
            update(Order)
            .where(Order.id == order_id, Order.status == "pending")
            .values(status="paid", provider_charge_id=charge_id)
            .execution_options(synchronize_session=False)
        )
        if result.rowcount == 1:
            order = session.get(Order, order_id, populate_existing=True)
            add_outbox_event(
                session,
                aggregate_type="auction",
                aggregate_id=str(order.auction_id),
                event_type="order.paid",
                payload={
                    "auction_id": order.auction_id,
                    "order_id": order.id,
                    "amount_minor": order.amount_minor,
                    "provider_charge_id": charge_id,
                },
                now=now,
            )


def _as_reserved(order: Order) -> ReservedOrder:
    return ReservedOrder(
        order_id=order.id,
        idempotency_key=order.idempotency_key,
        amount_minor=order.amount_minor,
        currency=order.currency,
        status=order.status,
        provider_charge_id=order.provider_charge_id,
    )
