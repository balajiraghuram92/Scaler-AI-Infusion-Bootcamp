"""Seed tests. The fixture-parsing test is offline. The database test needs TEST_DATABASE_URL and is skipped without it."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.engine import make_url

from app.db.models import Base, Product
from app.db.repository import SqlInventoryRepository
from app.db.seed import load_seed, read_seed_rows
from app.db.session import make_engine, make_session_factory

FIXTURE = Path(__file__).parent / "fixtures" / "inventory_seed.csv"


def test_fixture_rows_are_valid_and_unique():
    rows = read_seed_rows(FIXTURE)

    assert len(rows) == 12
    assert len({row.sku for row in rows}) == 12


@pytest.fixture
def pg_session_factory():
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
    rows = read_seed_rows(FIXTURE)

    load_seed(pg_session_factory, rows)
    load_seed(pg_session_factory, rows)  # a second run must not double the opening stock

    with pg_session_factory() as session:
        assert session.scalar(select(func.count()).select_from(Product)) == 12
    level = SqlInventoryRepository(pg_session_factory).get_stock_level("FX-001")
    assert level is not None
    assert level.on_hand == 14
