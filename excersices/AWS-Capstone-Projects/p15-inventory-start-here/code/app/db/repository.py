"""Stock reads, one chat-log write and one product upsert. Stock on hand = SUM(stock_movements.qty_change) per SKU.

The tools depend on the InventoryRepository protocol, not on SQLAlchemy, so tests can pass a fake.
Writes: log_chat appends to chat_log, and upsert_product changes reference data in products.
Neither touches stock_movements, so the app never changes stock (ADR-002, amended 27 Nov).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Protocol

from pydantic import BaseModel, Field, field_validator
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


class ProductIn(BaseModel):
    """POST /inventory body. Reference data only: no on-hand field, so the API cannot set stock."""

    sku: str = Field(min_length=3, max_length=32)
    name: str = Field(min_length=1, max_length=120)
    supplier: str = Field(min_length=1, max_length=120)
    unit_cost: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    avg_daily_demand: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    lead_time_days: int = Field(ge=0)
    safety_stock: int = Field(ge=0)

    @field_validator("sku", mode="before")
    @classmethod
    def _clean_sku(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value


class InventoryRepository(Protocol):
    def get_stock_level(self, sku: str) -> StockLevel | None: ...

    def list_stock_levels(self) -> list[StockLevel]: ...

    def log_chat(self, message: str, reply: str, tools_called: list[str]) -> None: ...

    def upsert_product(self, product: ProductIn) -> None: ...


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

    def upsert_product(self, product: ProductIn) -> None:
        with self._session_factory.begin() as session:
            row = session.get(Product, product.sku)
            if row is None:
                row = Product(sku=product.sku)
                session.add(row)
            for field, value in product.model_dump(exclude={"sku"}).items():
                setattr(row, field, value)
