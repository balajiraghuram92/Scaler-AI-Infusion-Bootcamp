"""SQLAlchemy 2.0 models. Money columns are integers in minor units (paise)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Auction(Base):
    __tablename__ = "auctions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200))
    seller_id: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(16), default="open")  # open | closed
    starting_price_minor: Mapped[int] = mapped_column(Integer)
    current_price_minor: Mapped[int] = mapped_column(Integer)
    min_increment_minor: Mapped[int] = mapped_column(Integer)
    highest_bidder_id: Mapped[str | None] = mapped_column(String(64), default=None)
    version: Mapped[int] = mapped_column(Integer, default=0)
    ends_at: Mapped[datetime] = mapped_column(DateTime)
    winner_id: Mapped[str | None] = mapped_column(String(64), default=None)
    winning_amount_minor: Mapped[int | None] = mapped_column(Integer, default=None)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)


class Bid(Base):
    __tablename__ = "bids"
    # Defence in depth: two accepted bids can never share one version of one auction.
    __table_args__ = (UniqueConstraint("auction_id", "version", name="uq_bids_auction_version"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    auction_id: Mapped[int] = mapped_column(ForeignKey("auctions.id"), index=True)
    bidder_id: Mapped[str] = mapped_column(String(64))
    amount_minor: Mapped[int] = mapped_column(Integer)
    version: Mapped[int] = mapped_column(Integer)  # auction version after this bid
    created_at: Mapped[datetime] = mapped_column(DateTime)


class OutboxEvent(Base):
    __tablename__ = "outbox_events"
    __table_args__ = (Index("ix_outbox_published_at", "published_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)  # event_id
    aggregate_type: Mapped[str] = mapped_column(String(32))
    aggregate_id: Mapped[str] = mapped_column(String(64))
    event_type: Mapped[str] = mapped_column(String(64))
    payload: Mapped[str] = mapped_column(Text)  # JSON text
    created_at: Mapped[datetime] = mapped_column(DateTime)
    published_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    traceparent: Mapped[str | None] = mapped_column(String(55), default=None)  # W3C, see observability/traceparent.py
    attempts: Mapped[int] = mapped_column(Integer, default=0)  # failed publish attempts (docs/adr/ADR-007)
    last_error: Mapped[str | None] = mapped_column(String(500), default=None)
    dead_lettered_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)  # set when given up
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)  # backoff: not before this (ADR-007)


class DeadLetter(Base):
    """Outbox rows the relay gave up on after its retry limit. Kept for an operator, never retried."""

    __tablename__ = "outbox_dead_letters"

    outbox_event_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_type: Mapped[str] = mapped_column(String(64))
    attempts: Mapped[int] = mapped_column(Integer)
    last_error: Mapped[str] = mapped_column(String(500))
    dead_lettered_at: Mapped[datetime] = mapped_column(DateTime)


class ConsumedEvent(Base):
    """Inbox table: one row per outbox event a consumer has handled. The primary key is the dedupe."""

    __tablename__ = "consumed_events"

    event_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    consumed_at: Mapped[datetime] = mapped_column(DateTime)


class WebhookEvent(Base):
    """Provider webhook ids already applied. A replayed event id is a no-op (docs/adr/ADR-005)."""

    __tablename__ = "payment_webhook_events"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    order_id: Mapped[int] = mapped_column(Integer, index=True)
    received_at: Mapped[datetime] = mapped_column(DateTime)


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    auction_id: Mapped[int] = mapped_column(ForeignKey("auctions.id"), unique=True)
    buyer_id: Mapped[str] = mapped_column(String(64))
    amount_minor: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(3))
    status: Mapped[str] = mapped_column(String(16))  # pending | paid
    idempotency_key: Mapped[str] = mapped_column(String(128), unique=True)
    provider_charge_id: Mapped[str | None] = mapped_column(String(128), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime)
