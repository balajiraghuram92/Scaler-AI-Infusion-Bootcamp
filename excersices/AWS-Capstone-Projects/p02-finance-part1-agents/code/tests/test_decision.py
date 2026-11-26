"""Buy / Hold / Sell thresholds: every fixture case, plus the fixture company's latest year."""

import json
from decimal import Decimal

import pytest

from app.finance.decision import stance_from_ratios
from app.finance.fixtures_io import load_statements
from app.finance.ratios import compute_all
from tests.helpers import FIXTURES

CASES = json.loads((FIXTURES / "stance_cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_threshold_cases(case):
    ratios = {name: Decimal(value) for name, value in case["ratios"].items()}
    assert stance_from_ratios(ratios) == case["expected"]


def test_fixture_company_latest_year_is_hold():
    latest = compute_all(load_statements(FIXTURES))["FY2025"]
    assert stance_from_ratios(latest) == "HOLD"  # current ratio 1.1 is below the 1.2 buy bar
