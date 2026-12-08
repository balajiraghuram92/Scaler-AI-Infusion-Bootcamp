"""Guardrails: input (ticker), tool (fiscal year) and output (numbers the model adds that no fact supports)."""

import pytest

from bots.finance_agent.finance.guards import check_ticker, check_year, numbers_in, unsupported_numbers


@pytest.mark.parametrize("ticker", ["BHLX", "A", "ABCDE"])
def test_valid_tickers_pass(ticker):
    assert check_ticker(ticker) == ticker


@pytest.mark.parametrize("ticker", ["", "bhlx", "TOOLONG", "BH LX", "../etc", "NVDA;DROP"])
def test_bad_tickers_stop_the_run(ticker):
    with pytest.raises(ValueError, match="not a ticker"):
        check_ticker(ticker)


def test_fiscal_year_must_be_fy_and_four_digits():
    assert check_year("FY2025") == "FY2025"
    for bad in ("2025", "FY25", "FY2025 ", "fy2025"):
        with pytest.raises(ValueError, match="not a fiscal year"):
            check_year(bad)


def test_numbers_compare_by_value_not_by_text():
    assert numbers_in("current ratio 1.1000 and 1.1") == {numbers_in("1.1").pop()}


def test_unsupported_number_is_reported_and_supported_one_is_not():
    facts = "FY2025: current_ratio 1.1000, roe 0.1167"
    assert unsupported_numbers("liquidity is 1.1 and returns are 0.1167", facts) == []
    assert unsupported_numbers("margin rose to 40 percent", facts) == ["40"]


def test_year_labels_are_not_read_as_numbers():
    assert numbers_in("FY2025 and FY2024") == set()
