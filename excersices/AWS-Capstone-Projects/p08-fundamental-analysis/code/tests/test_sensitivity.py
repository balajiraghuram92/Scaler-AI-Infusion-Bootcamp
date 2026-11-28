"""Sensitivity table for the stated DCF choices (28 Nov). Offline: the fixture company, patched constants only."""

import copy
from decimal import Decimal

from app import dcf
from app.schemas import CompanyFinancials
from app.sensitivity import GRID, sensitivity_rows


def _rows(payload: dict):
    return sensitivity_rows(CompanyFinancials.model_validate(payload))


def _row(rows, constant: str, value: str):
    return next(r for r in rows if r.constant == constant and r.value == Decimal(value))


def test_the_table_has_one_row_per_grid_value(company_payload):
    rows = _rows(company_payload)
    assert len(rows) == sum(len(values) for values in GRID.values()) == 18


def test_the_stated_default_reproduces_the_golden_value(company_payload):
    rows = _rows(company_payload)
    assert _row(rows, "GROWTH_CAP", "0.12").per_share == Decimal("30.92")
    assert _row(rows, "GROWTH_CAP", "0.12").change_pct == 0


def test_the_growth_cap_is_the_constant_that_moves_the_fixture(company_payload):
    rows = _rows(company_payload)
    low, high = _row(rows, "GROWTH_CAP", "0.10"), _row(rows, "GROWTH_CAP", "0.15")
    assert low.per_share < Decimal("30.92") < high.per_share  # more growth, higher value
    assert low.moved and high.moved
    assert low.growth == Decimal("0.10") and high.growth == Decimal("0.15")


def test_constants_the_fixture_never_reaches_leave_the_value_unchanged(company_payload):
    rows = _rows(company_payload)
    untouched = [r for r in rows if r.constant != "GROWTH_CAP"]
    assert all(r.change_pct == 0 and not r.moved for r in untouched)  # the fixture only hits the cap


def test_the_patch_is_undone_after_the_table(company_payload):
    _rows(company_payload)
    assert dcf.GROWTH_CAP == Decimal("0.12")
    assert dcf.LEVERAGE_TRIGGER == Decimal("3.0")


def test_a_leverage_row_moves_only_when_the_company_is_levered_and_falling(company_payload):
    payload = copy.deepcopy(company_payload)
    payload["years"][2]["total_debt"] = "4000.00"  # debt / equity 3.6, as in test_dcf.py
    payload["years"][2]["free_cash_flow"] = "100.00"  # below the prior 110
    rows = _rows(payload)
    # The stated default (3.0) already raises the discount here, so that row equals the baseline and does not move.
    assert _row(rows, "LEVERAGE_TRIGGER", "3.0").moved is False
    assert _row(rows, "LEVERAGE_TRIGGER", "3.0").change_usd == 0
    # At 4.0 the rule does not trip, the discount falls back to 9%, and the value rises against the baseline.
    raised = _row(rows, "LEVERAGE_TRIGGER", "4.0")
    assert raised.moved is True and raised.discount == Decimal("0.09")
    assert raised.change_usd > 0  # the value rises in USD even though the base is negative
    assert raised.change_pct is None  # so no percent is shown: it would be misleading against a negative base
