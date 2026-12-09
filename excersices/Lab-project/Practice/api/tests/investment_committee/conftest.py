"""Locally scoped pytest fixtures for offline investment_committee tests."""

import pytest

from bots.investment_committee.store import InMemoryCommitteeStore


@pytest.fixture
def committee_store() -> InMemoryCommitteeStore:
    return InMemoryCommitteeStore()
