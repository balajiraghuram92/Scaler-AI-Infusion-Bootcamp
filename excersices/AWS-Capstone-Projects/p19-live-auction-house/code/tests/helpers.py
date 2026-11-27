"""Read-only database helpers for assertions in the tests."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Auction, Bid, OutboxEvent, Order


def auction_row(session_factory: sessionmaker[Session], auction_id: int) -> Auction:
    with session_factory() as session:
        auction = session.get(Auction, auction_id)
    assert auction is not None, f"auction {auction_id} missing"
    return auction


def bid_count(session_factory: sessionmaker[Session], auction_id: int) -> int:
    stmt = select(func.count()).select_from(Bid).where(Bid.auction_id == auction_id)
    with session_factory() as session:
        return session.scalar(stmt) or 0


def outbox_count(session_factory: sessionmaker[Session], event_type: str | None = None) -> int:
    stmt = select(func.count()).select_from(OutboxEvent)
    if event_type is not None:
        stmt = stmt.where(OutboxEvent.event_type == event_type)
    with session_factory() as session:
        return session.scalar(stmt) or 0


def unpublished_count(session_factory: sessionmaker[Session]) -> int:
    stmt = (
        select(func.count())
        .select_from(OutboxEvent)
        .where(OutboxEvent.published_at.is_(None))
    )
    with session_factory() as session:
        return session.scalar(stmt) or 0


def orders_for(session_factory: sessionmaker[Session], auction_id: int) -> list[Order]:
    with session_factory() as session:
        return list(session.scalars(select(Order).where(Order.auction_id == auction_id)))


def fixed_clock(when: datetime) -> Callable[[], datetime]:
    """A clock that always reads `when`. Services take a clock, not a timestamp, for the bid path."""
    return lambda: when
