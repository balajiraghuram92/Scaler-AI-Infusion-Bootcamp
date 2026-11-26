"""Fixtures: a SQLite container with a counting fake LLM, seeded from fictional JSON, and an ASGI client."""

from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import httpx
import pytest
import pytest_asyncio
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401  (registers the tables on Base.metadata)
from app.config import Settings
from app.container import Container, build_container
from app.db import Base, make_engine, make_session_factory
from app.main import create_app
from tests.fakes import CountingFakeLLM, lesson_json
from tests.helpers import BODY, REVIEWER_ID, seed_catalogue


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        database_url=f"sqlite:///{tmp_path / 'app.db'}",
        llm_model="fake-model",
        reviewer_ids=frozenset({REVIEWER_ID}),
    )


@pytest.fixture
def fake_llm() -> CountingFakeLLM:
    # delay keeps the call in flight long enough for the stampede tests to overlap
    return CountingFakeLLM(responses=[lesson_json(BODY)], delay=0.05)


@pytest.fixture
def container(settings: Settings, fake_llm: CountingFakeLLM) -> Iterator[Container]:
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
async def client(container: Container) -> AsyncIterator[httpx.AsyncClient]:
    app = create_app(container)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield http
