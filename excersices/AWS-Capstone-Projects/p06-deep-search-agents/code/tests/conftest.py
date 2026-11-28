"""Shared fixtures. Imports stay light: each fixture imports the app module it needs when it is used, so a phase's tests
collect before later phases exist."""
import pytest


@pytest.fixture
def brief() -> str:
    from tests.loaders import load_brief

    return load_brief()


@pytest.fixture
def expected() -> dict[str, str]:
    from tests.loaders import load_expected

    return load_expected()


@pytest.fixture
def gold() -> dict:
    from tests.loaders import load_gold

    return load_gold()


@pytest.fixture
def deps():
    from tests.fakes import make_deps

    return make_deps()
