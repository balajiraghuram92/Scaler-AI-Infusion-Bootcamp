"""Intake normalisation: Indian dates, 12-hour times, rupee amounts. Examples are the site's."""

from decimal import Decimal

import pytest

from app.domain.normalise import to_24h, to_iso_date, to_rupees


def test_day_first_date_becomes_iso() -> None:
    assert to_iso_date("21/10/2026") == "2026-10-21"  # the site's example


def test_iso_date_passes_through() -> None:
    assert to_iso_date("2026-10-21") == "2026-10-21"


def test_impossible_date_is_refused() -> None:
    with pytest.raises(ValueError):
        to_iso_date("31/02/2026")


@pytest.mark.parametrize(
    ("text", "expected"),
    [("6:40 PM", "18:40"), ("12:05 AM", "00:05"), ("12:30 PM", "12:30"), ("19:45", "19:45")],
)
def test_times_become_24_hour(text: str, expected: str) -> None:
    assert to_24h(text) == expected


def test_out_of_range_time_is_refused() -> None:
    with pytest.raises(ValueError):
        to_24h("13:00 PM")


def test_rupee_amounts_become_exact_decimals() -> None:
    assert to_rupees("Rs. 22,500") == Decimal("22500.00")
    assert to_rupees("Rs.2,13,000") == Decimal("213000.00")  # Indian grouping


def test_non_numeric_amount_is_refused() -> None:
    with pytest.raises(ValueError):
        to_rupees("Rs. twenty thousand")
