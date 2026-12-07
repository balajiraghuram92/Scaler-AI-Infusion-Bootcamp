"""Shared fixtures for offline P03 tests."""

from pathlib import Path

import pytest

from app.tools import survey

FIXTURE = Path(__file__).parent / "fixtures" / "nps_survey_fictional.csv"


@pytest.fixture(autouse=True)
def survey_env(monkeypatch: pytest.MonkeyPatch):
    """Point NPS_SURVEY_PATH at the fictional fixture and clear the cached frame between tests."""
    monkeypatch.setenv("NPS_SURVEY_PATH", str(FIXTURE))
    survey._read.cache_clear()
    yield
    survey._read.cache_clear()


@pytest.fixture
def sqlite_url(tmp_path: Path) -> str:
    """Return a temporary file-backed SQLite URL for isolated DB tests."""
    return f"sqlite:///{tmp_path / 'nps.db'}"


@pytest.fixture
def sessions(sqlite_url: str):
    """Build schema and return a SQLAlchemy sessionmaker on a temporary SQLite DB."""
    from app.store import create_schema, make_engine, make_session_factory

    engine = make_engine(sqlite_url)
    create_schema(engine)
    return make_session_factory(engine)
