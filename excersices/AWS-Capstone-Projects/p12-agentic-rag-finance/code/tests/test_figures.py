"""The deterministic figure gate: every number in an answer must appear in the context it was written from."""

from app.evaluation.figures import unsupported_figures


def test_citation_ids_are_not_read_as_figures():
    assert unsupported_figures("Close in 2 days [trade-surveillance-policy#1].", ["Close within 2 business days"]) == []


def test_a_number_no_context_contains_is_reported():
    # 1.25 is the lender's covenant in the 10-K. Quoting it as the policy minimum is the site's "router" mistake.
    assert unsupported_figures("The minimum is 1.25 [acme_10k_excerpt#2].", ["quick ratio was 1.18"]) == ["1.25"]


def test_decimal_values_compare_by_value():
    assert unsupported_figures("The minimum is 1.0.", ["at least 1.00"]) == []


def test_a_year_inside_a_word_is_not_checked():
    assert unsupported_figures("Revenue in FY2024 rose.", []) == []


def test_a_repeated_unsupported_figure_is_reported_once():
    assert unsupported_figures("1.25 and again 1.25", ["quick ratio was 1.18"]) == ["1.25"]
