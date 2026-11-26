"""Shared fixtures. Everything here is offline: a fictional CSV, SQLite in tmp_path, a routed fake model."""

from pathlib import Path

import pytest

from app.store import create_schema, make_engine, make_session_factory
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
    return f"sqlite:///{tmp_path / 'nps.db'}"


@pytest.fixture
def sessions(sqlite_url: str):
    engine = make_engine(sqlite_url)
    create_schema(engine)
    return make_session_factory(engine)
