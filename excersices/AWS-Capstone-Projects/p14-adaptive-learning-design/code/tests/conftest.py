"""Fixtures. Later-phase imports happen inside the fixtures, so each phase's tests collect on their own.

Phase 1 needs only config, db and models. The `container` and `client` fixtures import the container and
the app (phases 3 to 11) when a test asks for them.
"""

from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import TYPE_CHECKING

import httpx
import pytest
import pytest_asyncio
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401  (phase 1: registers the tables on Base.metadata)
from app.config import Settings
from app.db import Base, make_engine, make_session_factory
from tests.fakes import CountingFakeLLM, lesson_json
from tests.helpers import BODY, REVIEWER_ID, seed_catalogue

if TYPE_CHECKING:
    from app.container import Container


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    # Tiny playlists and no retry delay, so the offline tests run fast and exercise the same code.
    return Settings(
        database_url=f"sqlite:///{tmp_path / 'app.db'}",
        llm_model="fake-model",
        reviewer_ids=frozenset({REVIEWER_ID}),
        retry_base_seconds=0.0,
        playlist_refill_below=1,
        playlist_min_items=1,
        playlist_max_items=3,
    )


@pytest.fixture
def fake_llm() -> CountingFakeLLM:
    # delay keeps the call in flight long enough for the stampede tests to overlap
    return CountingFakeLLM(responses=[lesson_json(BODY)], delay=0.05)


@pytest.fixture
def container(settings: Settings, fake_llm: CountingFakeLLM) -> Iterator["Container"]:
    from app.container import build_container

    built = build_container(settings, llm=fake_llm)
    seed_catalogue(built.session_factory)
    yield built
    built.engine.dispose()


@pytest.fixture
def sf(tmp_path: Path) -> Iterator[sessionmaker]:
    """A bare session factory with all tables, for unit tests that do not need the API."""
    engine = make_engine(f"sqlite:///{tmp_path / 'unit.db'}")
    Base.metadata.create_all(engine)
    yield make_session_factory(engine)
    engine.dispose()


@pytest_asyncio.fixture
async def client(container: "Container") -> AsyncIterator[httpx.AsyncClient]:
    from app.main import create_app

    app = create_app(container)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield http
