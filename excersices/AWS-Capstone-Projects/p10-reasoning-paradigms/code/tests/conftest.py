"""Shared fixtures: the fictional earnings week, its Task and AnswerKey, and the placeholder price config."""

from pathlib import Path

import pytest

from app.config import load_prices
from app.core.fixture import load_fixture, to_task
from app.core.schemas import Fixture

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "earnings_week.json"


@pytest.fixture(scope="session")
def fixture_data() -> Fixture:
    return load_fixture(FIXTURE)


@pytest.fixture
def task(fixture_data: Fixture):
    return to_task(fixture_data)


@pytest.fixture
def key(fixture_data: Fixture):
    return fixture_data.answer_key


@pytest.fixture(scope="session")
def prices():
    return load_prices()
