"""Shared fixtures. Every company, person, domain and page is fictional and lives in tests/fixtures/."""
import pytest

from app.graph.deps import Deps
from tests.fakes import load_brief, load_expected, make_deps


@pytest.fixture
def brief() -> str:
    return load_brief()


@pytest.fixture
def expected() -> dict[str, str]:
    return load_expected()


@pytest.fixture
def deps() -> Deps:
    return make_deps()
