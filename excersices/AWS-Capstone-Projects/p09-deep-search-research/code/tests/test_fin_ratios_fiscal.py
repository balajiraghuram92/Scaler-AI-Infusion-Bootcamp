"""Ratios with Decimal (the site's worked NVIDIA numbers) and the fiscal calendar trap."""
from decimal import Decimal

import pytest

from app.fin.fiscal import calendar_label, dominant_calendar_year, fiscal_quarter_months, fiscal_year_months
from app.fin.ratios import growth_pct, pct, pe_ratio, to_millions

D = Decimal


def test_site_worked_numbers_for_nvidia():
    assert to_millions(D("60922000000")) == D("60922.0")
    assert growth_pct(D("60922000000"), D("26974000000")) == D("125.9")
    assert pct(D("44301000000"), D("60922000000")) == D("72.7")  # gross margin
    assert pct(D("32972000000"), D("60922000000")) == D("54.1")  # operating margin
    assert pe_ratio(D("817.2"), D("11.93")) == D("68.5")


def test_unknown_inputs_give_none_not_zero():
    assert pct(None, D("100")) is None
    assert pct(D("5"), D("0")) is None
    assert growth_pct(D("100"), None) is None
    assert growth_pct(D("100"), D("0")) is None
    assert to_millions(None) is None


def test_pe_is_none_for_a_loss_and_for_zero_earnings():
    assert pe_ratio(D("10"), D("-1.5")) is None
    assert pe_ratio(D("10"), D("0")) is None
    assert pe_ratio(None, D("2")) is None


def test_rounding_is_half_up_to_one_decimal():
    assert pct(D("1"), D("3")) == D("33.3")
    assert pct(D("1"), D("8")) == D("12.5")
    assert growth_pct(D("105"), D("100")) == D("5.0")


def test_nvidia_fiscal_year_2024_runs_feb_2023_to_jan_2024():
    months = fiscal_year_months(1, 2024)
    assert months[0] == (2023, 2)
    assert months[-1] == (2024, 1)
    assert len(months) == 12


def test_nvidia_fiscal_year_is_mostly_calendar_2023():
    assert dominant_calendar_year(1, 2024) == 2023


def test_nvidia_fourth_quarter_spans_two_calendar_quarters():
    assert fiscal_quarter_months(1, 2024, 4) == [(2023, 11), (2023, 12), (2024, 1)]
    assert calendar_label(1, 2024, 4) == "Nov 2023 to Jan 2024 (spans 2 calendar quarters)"


def test_december_year_end_quarter_matches_a_calendar_quarter():
    assert calendar_label(12, 2024, 1) == "CY2024 Q1"


def test_a_tie_goes_to_the_later_year():
    assert dominant_calendar_year(6, 2024) == 2024  # July 2023 to June 2024 is six months in each year


def test_bad_month_or_quarter_is_rejected():
    with pytest.raises(ValueError):
        fiscal_year_months(13, 2024)
    with pytest.raises(ValueError):
        calendar_label(1, 2024, 5)
