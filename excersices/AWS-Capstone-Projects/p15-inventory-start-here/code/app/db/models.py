"""SQLAlchemy 2.0 models. Stock on hand is not stored: it is the sum of the movement ledger per SKU.

A stored on_hand column can drift from the real movements. A ledger cannot, because every change is a row.
The reorder point is not stored either. It is computed from demand, lead time and safety stock (app/agent/reorder.py).
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"

    sku: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    supplier: Mapped[str] = mapped_column(String(120))
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    avg_daily_demand: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    lead_time_days: Mapped[int] = mapped_column(Integer)
    safety_stock: Mapped[int] = mapped_column(Integer)


class StockMovement(Base):
    __tablename__ = "stock_movements"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    sku: Mapped[str] = mapped_column(ForeignKey("products.sku"), index=True)
    qty_change: Mapped[int] = mapped_column(Integer)  # positive = receipt or opening, negative = sale
    reason: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ChatLog(Base):
    __tablename__ = "chat_log"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    message: Mapped[str] = mapped_column(Text)
    reply: Mapped[str] = mapped_column(Text)
    tools_called: Mapped[str] = mapped_column(Text)  # comma-separated tool names, in call order
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
