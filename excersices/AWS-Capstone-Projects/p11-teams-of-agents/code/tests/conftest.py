"""Shared fixtures: fictional policy, claims and companies, loaded from tests/fixtures."""

import pytest

from app.claims.data import load_claims, load_policy
from app.committee.data import load_companies
from helpers import FIXTURES


@pytest.fixture
def policy():
    return load_policy(FIXTURES / "policy.json")


@pytest.fixture
def claims():
    return {row["claim_id"]: row for row in load_claims(FIXTURES / "claims.json")}


@pytest.fixture
def companies():
    return load_companies(FIXTURES / "companies.json")
