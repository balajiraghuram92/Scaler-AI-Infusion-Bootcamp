"""Pytest setup. Scripted-model helpers live in tests/helpers.py. Nothing here touches the network."""

from pathlib import Path

import pytest

from tests.finance_agent.helpers import FIXTURES


@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES
