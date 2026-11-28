"""Narrative number check: rounding, percents, fiscal years and the rule numbers. Offline, no model."""

from decimal import Decimal

from app.numbercheck import allowed_values, unmatched


def test_a_rounded_number_matches_the_metric_at_its_own_precision():
    assert unmatched("about 17 percent higher", [Decimal("16.9")]) == []  # 16.9 rounds to 17 at 0 places
    assert unmatched("DCF base 30.92", [Decimal("30.918")]) == []  # 30.918 rounds to 30.92 at 2 places
    assert unmatched("DCF base 30.9", [Decimal("30.918")]) == []  # and to 30.9 at 1 place


def test_a_number_the_metrics_do_not_hold_is_flagged():
    assert unmatched("margin near 45 percent", [Decimal("16.9")]) == ["45"]
    assert unmatched("price 31.5", [Decimal("30.918")]) == ["31.5"]


def test_a_fraction_metric_can_be_quoted_as_a_percent():
    allowed = allowed_values({"gross_margin": Decimal("0.4")}, [], [])  # builds 0.4 and 0.4 x 100 = 40.0
    assert unmatched("gross margin 40 percent", allowed) == []


def test_fiscal_years_are_allowed_and_other_years_are_not():
    allowed = allowed_values({}, [2023, 2024, 2025], [])
    assert unmatched("revenue rose from 2023 to 2025", allowed) == []
    assert unmatched("a forecast for 2026", allowed) == ["2026"]


def test_rule_numbers_are_allowed_without_being_metrics():
    assert unmatched("even after the 20 percent stress", allowed_values({}, [], [Decimal("20")])) == []


def test_words_and_codes_are_not_read_as_numbers():
    assert unmatched("Q4 results and the three fiscal years", []) == []


def test_number_words_with_a_unit_are_checked():
    assert unmatched("growth of twenty-five percent a year", [Decimal("25")]) == []
    assert unmatched("margin fell by three points", [Decimal("16.9")]) == ["three"]
    assert unmatched("grew twenty-five percent", [Decimal("16.9")]) == ["twenty-five"]


def test_a_number_word_without_a_unit_is_prose_and_is_not_checked():
    assert unmatched("one of the reasons for the fall", []) == []
    assert unmatched("two analysts agree", []) == []


def test_number_words_keep_their_place_in_the_error_list():
    assert unmatched("forty-five percent, then 31.5 and four times", []) == ["forty-five", "31.5", "four"]
