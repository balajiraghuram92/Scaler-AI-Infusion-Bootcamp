"""Seed tests. The fixture-parsing test is offline. The database test needs TEST_DATABASE_URL and is skipped without it."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from sqlalchemy.engine import make_url

FIXTURE = Path(__file__).parent / "fixtures" / "inventory_seed.csv"


def test_fixture_rows_are_valid_and_unique():
    from app.db.seed import read_seed_rows

    rows = read_seed_rows(FIXTURE)

    assert len(rows) == 3
    assert len({row.sku for row in rows}) == 3


def test_seed_uses_the_admin_url_when_it_is_set(monkeypatch):
    from app.db import seed

    monkeypatch.setattr(seed, "load_env", lambda: None)
    monkeypatch.setenv("SEED_DATABASE_URL", "postgresql+psycopg://admin:x@h:5432/db?sslmode=require")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://app:x@h:5432/db?sslmode=require")

    assert seed.seed_url() == "postgresql+psycopg://admin:x@h:5432/db?sslmode=require"


def test_seed_falls_back_to_database_url_and_names_it_when_both_are_missing(monkeypatch):
    from app.db import seed

    monkeypatch.setattr(seed, "load_env", lambda: None)
    monkeypatch.delenv("SEED_DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValueError, match="DATABASE_URL"):
        seed.seed_url()


@pytest.fixture
def pg_session_factory():
    from app.db.models import Base
    from app.db.session import make_engine, make_session_factory

    url = os.getenv("TEST_DATABASE_URL", "").strip()
    if not url:
        pytest.skip("set TEST_DATABASE_URL to a throwaway PostgreSQL database to run the DB seed test")
    database = make_url(url).database or ""
    if "test" not in database:
        raise RuntimeError("refusing to reset a database whose name does not contain 'test'")
    engine = make_engine(url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield make_session_factory(engine)
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_seed_loads_fixture_rows_and_is_idempotent(pg_session_factory):
    from sqlalchemy import func, select

    from app.db.models import Product, StockMovement
    from app.db.repository import SqlInventoryRepository
    from app.db.seed import load_seed, read_seed_rows

    rows = read_seed_rows(FIXTURE)

    load_seed(pg_session_factory, rows)
    load_seed(pg_session_factory, rows)  # a second run must not double the opening stock

    with pg_session_factory() as session:
        assert session.scalar(select(func.count()).select_from(Product)) == 3
        assert session.scalar(select(func.count()).select_from(StockMovement).where(StockMovement.sku == "SKU001")) == 1
    level = SqlInventoryRepository(pg_session_factory).get_stock_level("SKU001")
    assert level is not None
    assert level.on_hand == 100
