"""Shared fixtures. Everything runs offline: SQLite file in tmp_path, fake provider, in-memory adapters."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

# Only Phase 0-1 modules at the top, so a Phase 1 build collects. Later-phase fixtures import inside.
from app.core.config import Settings
from app.db.session import create_schema, make_engine, make_session_factory
from app.services.auctions import create_auction

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "auctions.json"
NOW = datetime(2026, 11, 1, 10, 0, 0)  # naive UTC, as the app stores it


@pytest.fixture
def now() -> datetime:
    return NOW


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(database_url=f"sqlite:///{tmp_path / 'auction.db'}")


@pytest.fixture
def engine(settings: Settings) -> Iterator[Engine]:
    engine = make_engine(settings.database_url)
    create_schema(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session_factory(engine: Engine) -> sessionmaker[Session]:
    return make_session_factory(engine)


@pytest.fixture
def broker():  # Phase 4
    from app.adapters.broker import InMemoryBroker

    return InMemoryBroker()


@pytest.fixture
def pubsub():  # Phase 4
    from app.adapters.pubsub import InMemoryPubSub

    return InMemoryPubSub()


@pytest.fixture
def provider():  # Phase 6
    from tests.fakes import FakePaymentProvider

    return FakePaymentProvider()


@pytest.fixture
def tracer():  # Phase 7 (ListTracer). Phase 2 tests can pass any object with span() here.
    from app.observability.tracing import ListTracer

    return ListTracer()


@pytest.fixture
def make_auction(session_factory: sessionmaker[Session], now: datetime) -> Callable[..., int]:
    def _make(
        *,
        seller_id: str = "seller-fictional-ada",
        title: str = "Test lot (fictional)",
        starting_price_minor: int = 100_000,
        increment_minor: int = 10_000,
        duration_minutes: int = 60,
    ) -> int:
        return create_auction(
            session_factory,
            seller_id=seller_id,
            title=title,
            starting_price_minor=starting_price_minor,
            increment_minor=increment_minor,
            ends_at=now + timedelta(minutes=duration_minutes),
            now=now,
        )

    return _make


@pytest.fixture
def fixture_data() -> dict:
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


@pytest.fixture
def seeded_auctions(session_factory: sessionmaker[Session], now: datetime, fixture_data: dict) -> dict[str, int]:
    ids: dict[str, int] = {}
    for item in fixture_data["auctions"]:
        ids[item["key"]] = create_auction(
            session_factory,
            seller_id=item["seller_id"],
            title=item["title"],
            starting_price_minor=item["starting_price_minor"],
            increment_minor=item["increment_minor"],
            ends_at=now + timedelta(minutes=item["duration_minutes"]),
            now=now,
        )
    return ids
