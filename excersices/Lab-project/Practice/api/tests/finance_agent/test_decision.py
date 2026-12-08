"""Buy / Hold / Sell thresholds: every fixture case, plus the fixture company's latest year."""

import json
from decimal import Decimal

import pytest

from bots.finance_agent.finance.decision import stance_from_ratios
from bots.finance_agent.finance.fixtures_io import load_statements
from bots.finance_agent.finance.ratios import compute_all
from tests.finance_agent.helpers import FIXTURES

CASES = json.loads((FIXTURES / "stance_cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_threshold_cases(case):
    ratios = {name: Decimal(value) for name, value in case["ratios"].items()}
    assert stance_from_ratios(ratios) == case["expected"]


def test_fixture_company_latest_year_is_hold():
    latest = compute_all(load_statements(FIXTURES))["FY2025"]
    assert stance_from_ratios(latest) == "HOLD"  # current ratio 1.1 is below the 1.2 buy bar


def test_watchlist_has_three_tripwires_with_current_values():
    from bots.finance_agent.finance.decision import watchlist

    latest = compute_all(load_statements(FIXTURES))["FY2025"]
    lines = watchlist(latest)
    assert len(lines) == 3
    assert lines[0].startswith("current_ratio 1.1000: SELL below 1.0; BUY needs 1.2")
    assert lines[1].startswith("debt_to_equity 0.5000: SELL above 1.5")
    assert lines[2].startswith("roe 0.1167: SELL below 0; BUY needs 0.10")
