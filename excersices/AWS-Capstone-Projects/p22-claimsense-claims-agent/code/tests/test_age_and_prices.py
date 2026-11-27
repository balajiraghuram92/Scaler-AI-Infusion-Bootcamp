"""Vehicle age in whole months (drives DEP-1 metal depreciation) and the rupee cost per call."""

from datetime import date
from decimal import Decimal

import pytest

from app.core.prices import cost_inr
from app.domain.motor import age_in_months


def test_clm_1001_vehicle_is_38_months_old_on_the_loss_date() -> None:
    assert age_in_months(date(2023, 8, 21), date(2026, 10, 21)) == 38  # the site's 38 months for CLM-1001


def test_a_month_only_counts_once_its_day_is_reached() -> None:
    assert age_in_months(date(2023, 8, 21), date(2026, 10, 20)) == 37
    assert age_in_months(date(2023, 8, 21), date(2026, 10, 21)) == 38


def test_one_call_of_2500_input_and_300_output_tokens_costs_35_paise() -> None:
    # (2500 x US$1 + 300 x US$5) / 1,000,000 = US$0.004, x 88 = Rs. 0.352, rounded half up to Rs. 0.35
    assert cost_inr(2500, 300) == Decimal("0.35")


def test_zero_tokens_cost_nothing_and_negative_counts_are_refused() -> None:
    assert cost_inr(0, 0) == Decimal("0.00")
    with pytest.raises(ValueError):
        cost_inr(-1, 0)
