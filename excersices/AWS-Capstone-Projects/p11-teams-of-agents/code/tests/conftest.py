"""Shared fixtures: fictional policy, claims and companies, loaded from tests/fixtures.

Later-phase imports happen inside each fixture, so a Phase 0 or Phase 1 run collects with only those files present.
"""

import pytest

from helpers import FIXTURES


@pytest.fixture
def policy():
    from app.claims.data import load_policy

    return load_policy(FIXTURES / "policy.json")


@pytest.fixture
def claims():
    from app.claims.data import load_claims

    return {row["claim_id"]: row for row in load_claims(FIXTURES / "claims.json")}


@pytest.fixture
def companies():
    from app.committee.data import load_companies

    return load_companies(FIXTURES / "companies.json")
