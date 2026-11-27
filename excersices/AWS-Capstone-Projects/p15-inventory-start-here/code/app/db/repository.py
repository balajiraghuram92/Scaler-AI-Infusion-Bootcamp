"""Stock reads and one chat-log write. Stock on hand = SUM(stock_movements.qty_change) per SKU.

The tools depend on the InventoryRepository protocol, not on SQLAlchemy, so tests can pass a fake.
The only write is log_chat, which appends one row to chat_log. Stock is never written by the app.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Protocol

from pydantic import BaseModel
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import ChatLog, Product, StockMovement


class StockLevel(BaseModel):
    sku: str
    name: str
    supplier: str
    unit_cost: Decimal
    avg_daily_demand: Decimal
    lead_time_days: int
    safety_stock: int
    on_hand: int


class InventoryRepository(Protocol):
    def get_stock_level(self, sku: str) -> StockLevel | None: ...

    def list_stock_levels(self) -> list[StockLevel]: ...

    def log_chat(self, message: str, reply: str, tools_called: list[str]) -> None: ...


_LEVELS: Select = (
    select(Product, func.coalesce(func.sum(StockMovement.qty_change), 0))
    .outerjoin(StockMovement, StockMovement.sku == Product.sku)
    .group_by(Product.sku)
)


def _to_level(row: tuple[Product, int]) -> StockLevel:
    product, on_hand = row
    return StockLevel(
        sku=product.sku,
        name=product.name,
        supplier=product.supplier,
        unit_cost=product.unit_cost,
        avg_daily_demand=product.avg_daily_demand,
        lead_time_days=product.lead_time_days,
        safety_stock=product.safety_stock,
        on_hand=int(on_hand),
    )


class SqlInventoryRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get_stock_level(self, sku: str) -> StockLevel | None:
        with self._session_factory() as session:
            row = session.execute(_LEVELS.where(Product.sku == sku)).one_or_none()
        return _to_level(tuple(row)) if row is not None else None

    def list_stock_levels(self) -> list[StockLevel]:
        with self._session_factory() as session:
            rows = session.execute(_LEVELS.order_by(Product.sku)).all()
        return [_to_level(tuple(row)) for row in rows]

    def log_chat(self, message: str, reply: str, tools_called: list[str]) -> None:
        with self._session_factory.begin() as session:
            session.add(ChatLog(message=message, reply=reply, tools_called=",".join(tools_called)))
