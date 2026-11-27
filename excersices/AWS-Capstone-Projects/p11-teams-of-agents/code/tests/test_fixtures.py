"""Phase 0: the fixtures load into their models. Imports only Phase 0 modules."""

from app.claims.data import load_claims, load_policy
from app.committee.data import load_cases
from helpers import FIXTURES


def test_committee_fixture_has_20_cases_for_known_companies(companies):
    cases = load_cases(FIXTURES / "committee_cases.json")
    assert len(cases) == 20
    assert len({c.case_id for c in cases}) == 20
    assert {c.company_id for c in cases} <= set(companies)


def test_claims_and_policy_fixtures_load():
    assert load_policy(FIXTURES / "policy.json").policy_id == "AB-HEALTH-GOLD-2026"
    assert len(load_claims(FIXTURES / "claims.json")) == 4
