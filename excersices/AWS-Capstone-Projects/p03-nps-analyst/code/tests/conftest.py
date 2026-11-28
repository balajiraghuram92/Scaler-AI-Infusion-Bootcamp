"""Shared fixtures. Everything here is offline: a fictional CSV, SQLite in tmp_path, a routed fake model.

Import order (fix pass, 27 Nov): only the Phase 1 module (app.tools.survey) is imported at the top.
Phase 6 (app.store) is imported inside the fixture that needs it, so Phase 0 to 5 tests collect alone.
"""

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
    return f"sqlite:///{tmp_path / 'nps.db'}"


@pytest.fixture
def sessions(sqlite_url: str):
    from app.store import create_schema, make_engine, make_session_factory  # Phase 6 module

    engine = make_engine(sqlite_url)
    create_schema(engine)
    return make_session_factory(engine)
