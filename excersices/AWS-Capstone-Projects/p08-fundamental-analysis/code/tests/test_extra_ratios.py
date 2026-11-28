"""P7 golden values: balance-sheet ratios, dividend payout and yield, forward P/E and EV/revenue. Offline.

Fixture 2025 values: total assets 2000, current assets 600, current liabilities 300, inventory 150,
dividends 40, net income 165, market cap 3000, EV 3170, revenue 1210, eps_forward 1.80, price 30.
"""

import copy
from decimal import Decimal

import pytest

from app import metrics
from app.schemas import CompanyFinancials


def load(payload: dict) -> CompanyFinancials:
    return CompanyFinancials.model_validate(payload)


def test_balance_sheet_ratios(company_payload):
    m = metrics.ratio_metrics(load(company_payload))
    assert m["roa"] == Decimal("0.0825")  # 165 / 2000
    assert m["current_ratio"] == Decimal("2.0000")  # 600 / 300
    assert m["quick_ratio"] == Decimal("1.5000")  # (600 - 150) / 300


def test_dividend_payout_yield_and_multiples(company_payload):
    m = metrics.valuation_metrics(load(company_payload))
    assert m["ev_to_revenue"] == Decimal("2.62")  # 3170 / 1210 = 2.6198
    assert m["dividend_yield"] == Decimal("0.0133")  # 40 / 3000
    assert m["payout_ratio"] == Decimal("0.2424")  # 40 / 165
    assert m["forward_pe"] == Decimal("16.67")  # 30 / 1.80 = 16.666...


def test_forward_pe_is_optional(company_payload):
    payload = copy.deepcopy(company_payload)
    del payload["market"]["eps_forward"]
    assert "forward_pe" not in metrics.valuation_metrics(load(payload))


def test_eps_forward_as_a_json_number_is_refused(company_payload):
    payload = copy.deepcopy(company_payload)
    payload["market"]["eps_forward"] = 1.8  # a bare number arrives as a float
    with pytest.raises(ValueError):
        load(payload)


def test_zero_total_assets_is_refused(company_payload):
    payload = copy.deepcopy(company_payload)
    payload["years"][-1]["total_assets"] = "0.00"
    with pytest.raises(ValueError):
        load(payload)
