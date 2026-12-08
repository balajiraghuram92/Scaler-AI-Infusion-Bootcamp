"""Shared fixtures for offline P03 tests (zero SQLite; pure InMemoryRunStore)."""

from pathlib import Path

import pytest

from bots.nps_analyst.tools import survey
from tests.nps_analyst.fakes import InMemoryRunStore

FIXTURE = Path(__file__).parent / "fixtures" / "nps_survey_fictional.csv"


@pytest.fixture(autouse=True)
def survey_env(monkeypatch: pytest.MonkeyPatch):
    """Point NPS_SURVEY_PATH at the fictional fixture and clear the cached frame between tests."""
    monkeypatch.setenv("NPS_SURVEY_PATH", str(FIXTURE))
    survey._read.cache_clear()
    yield
    survey._read.cache_clear()


@pytest.fixture
def run_store() -> InMemoryRunStore:
    """Return a clean in-memory run store fake for isolated offline tests."""
    return InMemoryRunStore()
