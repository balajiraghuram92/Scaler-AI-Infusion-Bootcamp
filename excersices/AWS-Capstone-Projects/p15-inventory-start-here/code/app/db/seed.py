"""Load the fictional seed fixture into PostgreSQL. Run from code/: python -m app.db.seed [path.csv]

Idempotent: a re-run updates product details, and adds opening stock only for SKUs with no movements yet.
Creates the tables first (create_all), so it runs as the admin login: SEED_DATABASE_URL, or DATABASE_URL if unset.
The app role cannot create tables (scripts/least_privilege.sql). Alembic migrations are an extra phase.
"""

from __future__ import annotations

import csv
import os
import sys
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import load_env, require_env
from app.db.models import Base, Product, StockMovement
from app.db.session import make_engine, make_session_factory

DEFAULT_CSV = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "inventory_seed.csv"


class SeedRow(BaseModel):
    sku: str = Field(min_length=3, max_length=32)
    name: str = Field(min_length=1, max_length=120)
    supplier: str = Field(min_length=1, max_length=120)
    unit_cost: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    avg_daily_demand: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    lead_time_days: int = Field(ge=0)
    safety_stock: int = Field(ge=0)
    opening_qty: int = Field(ge=0)


def read_seed_rows(path: Path) -> list[SeedRow]:
    with path.open(newline="", encoding="utf-8") as handle:
        return [SeedRow.model_validate(row) for row in csv.DictReader(handle)]


def load_seed(session_factory: sessionmaker[Session], rows: list[SeedRow]) -> int:
    with session_factory.begin() as session:
        for row in rows:
            product = session.get(Product, row.sku)
            if product is None:
                product = Product(sku=row.sku)
                session.add(product)
            product.name = row.name
            product.supplier = row.supplier
            product.unit_cost = row.unit_cost
            product.avg_daily_demand = row.avg_daily_demand
            product.lead_time_days = row.lead_time_days
            product.safety_stock = row.safety_stock
            first_movement_id = session.scalar(
                select(StockMovement.id).where(StockMovement.sku == row.sku).limit(1)
            )
            if first_movement_id is None and row.opening_qty > 0:
                session.add(StockMovement(sku=row.sku, qty_change=row.opening_qty, reason="opening"))
    return len(rows)


def seed_url() -> str:
    """The admin URL for seeding. SEED_DATABASE_URL wins; DATABASE_URL is the fallback for local runs."""
    load_env()
    return (os.getenv("SEED_DATABASE_URL") or "").strip() or require_env("DATABASE_URL")


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    csv_path = Path(args[0]) if args else DEFAULT_CSV
    engine = make_engine(seed_url())
    Base.metadata.create_all(engine)
    count = load_seed(make_session_factory(engine), read_seed_rows(csv_path))
    print(f"Seeded {count} products from {csv_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
