"""Locally scoped pytest fixtures for offline claimsense tests."""

import pytest

from bots.claimsense.store import InMemoryClaimStore


@pytest.fixture
def claim_store() -> InMemoryClaimStore:
    return InMemoryClaimStore()
