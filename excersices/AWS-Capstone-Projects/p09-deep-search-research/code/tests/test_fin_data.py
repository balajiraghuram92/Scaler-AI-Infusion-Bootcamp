"""Tool parsers, offline: the site's NVIDIA payload becomes clean metrics, risk text is trimmed, news is one text block."""
from decimal import Decimal

import pytest

from app.fin.data import edgar_user_agent, format_news, parse_amount, parse_metrics, trim_risk_section
from tests.fin_fakes import load_fixture


def test_table_cells_become_millions_with_negatives_and_units():
    assert parse_amount("$89,394") == Decimal("89394.0")
    assert parse_amount("(1,234)") == Decimal("-1234.0")  # accounting negative
    assert parse_amount("1.2B") == Decimal("1200.0")
    assert parse_amount("1,234,500 thousand") == Decimal("1234.5")


def test_a_bare_parenthesised_number_is_positive_unless_the_row_is_accounting():
    # 28 Nov decision: '(12)' with no $, comma or decimal stays positive, so a footnote is never a negative.
    assert parse_amount("(1)") == Decimal("1.0")
    assert parse_amount("(12)") == Decimal("12.0")
    assert parse_amount("(12)", accounting_row=True) == Decimal("-12.0")
    assert parse_amount("(1,234)") == Decimal("-1234.0")  # a comma makes it a clear accounting negative
    assert parse_amount("($12)") == Decimal("-12.0")  # a dollar sign makes it a clear accounting negative


def test_text_and_unbalanced_parentheses_are_still_refused():
    with pytest.raises(ValueError):
        parse_amount("twelve")
    with pytest.raises(ValueError):
        parse_amount("(12")  # unbalanced parentheses


def test_a_footnote_marker_after_an_amount_is_dropped_and_the_amount_kept():
    assert parse_amount("24,631 (1)") == Decimal("24631.0")  # the marker is not part of the amount
    assert parse_amount("$89,394 (3)", "billion") == Decimal("89394000.0")
    assert parse_amount("(1,234) (2)") == Decimal("-1234.0")  # the accounting negative stays negative


TOC_AND_BODY = (
    "TABLE OF CONTENTS Item 1. Business 3 Item 1A. Risk Factors 9 Item 1B. Unresolved Staff Comments 20 "
    "Item 1. Business We design chips. "
    "Item 1A. Risk Factors Our supply chain depends on a few foundries. Export rules may cut our sales. "
    "Item 1B. Unresolved Staff Comments None."
)


def test_nvidia_payload_becomes_the_site_numbers():
    payload = load_fixture("fin_payloads.json")
    metrics = parse_metrics("nvda", payload["income_payload"], payload["snapshot_payload"])
    assert metrics.ticker == "NVDA"
    assert metrics.fiscal_year == 2024
    assert metrics.year_end_month == 1
    assert metrics.revenue == Decimal("60922.0")
    assert metrics.revenue_growth == Decimal("125.9")
    assert metrics.eps == Decimal("11.93")
    assert metrics.gross_margin == Decimal("72.7")
    assert metrics.operating_margin == Decimal("54.1")
    assert metrics.pe_ratio == Decimal("68.5")
    assert metrics.market_cap is None  # not in the payload, so unknown, not zero


def test_one_year_of_statements_gives_no_growth():
    payload = load_fixture("fin_payloads.json")
    income = {"income_statements": payload["income_payload"]["income_statements"][:1]}
    metrics = parse_metrics("NVDA", income, payload["snapshot_payload"])
    assert metrics.revenue_growth is None
    assert metrics.revenue == Decimal("60922.0")


def test_negative_eps_gives_no_pe():
    payload = load_fixture("fin_payloads.json")
    payload["income_payload"]["income_statements"][0]["earnings_per_share"] = -2.5
    metrics = parse_metrics("NVDA", payload["income_payload"], payload["snapshot_payload"])
    assert metrics.pe_ratio is None


def test_no_statements_is_an_error_not_an_empty_form():
    with pytest.raises(ValueError, match="no income statements"):
        parse_metrics("NVDA", {"income_statements": []}, {"snapshot": {"price": 1}})


def test_trim_risk_section_reads_the_body_not_the_table_of_contents():
    section = trim_risk_section(TOC_AND_BODY)
    assert section.startswith("Item 1A. Risk Factors Our supply chain")
    assert "Item 1B" not in section
    assert "Item 1. Business" not in section


def test_trim_risk_section_limits_the_length():
    long_text = "Item 1A. Risk Factors " + "risk " * 5000
    assert len(trim_risk_section(long_text, max_chars=100)) == 100


def test_missing_item_1a_is_an_error():
    with pytest.raises(ValueError, match="Item 1A"):
        trim_risk_section("A filing with no risk section at all.")


def test_news_becomes_one_block_and_skips_unusable_rows():
    payload = {
        "results": [
            {"title": "Chips up", "url": "https://reuters.com/a", "content": "Demand rose."},
            {"title": "No link", "url": "", "content": "dropped"},
            {"title": "No text", "url": "https://ft.com/b", "content": ""},
        ]
    }
    text = format_news(payload)
    assert text == "Chips up (https://reuters.com/a)\nDemand rose."


def test_edgar_user_agent_needs_an_address():
    assert "contact@example.test" in edgar_user_agent("contact@example.test")
    with pytest.raises(ValueError, match="SEC_EDGAR_EMAIL"):
        edgar_user_agent("  ")
