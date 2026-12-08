"""Guardrail extras (27 Nov pass): restricted tickers, account-like numbers, and risks with no ratio behind them. Offline."""

import pytest

from bots.finance_agent.finance.guards import account_like_numbers, check_not_restricted, risks_without_ratio
from bots.finance_agent.finance.ratios import RATIO_FUNCS

RESTRICTED = frozenset({"BHLX"})  # fictional; the real restricted list is a learner decision


def test_a_restricted_ticker_never_reaches_the_data_call():
    with pytest.raises(ValueError, match="restricted list"):
        check_not_restricted("BHLX", RESTRICTED)


def test_an_allowed_ticker_passes():
    assert check_not_restricted("ACME", RESTRICTED) == "ACME"


def test_runs_of_eight_or_more_digits_look_like_account_numbers():
    assert account_like_numbers("Pay to account 123456789 today") == ["123456789"]
    assert account_like_numbers("Margin 46.9 percent, FY2025, 1.1000") == []


def test_a_risk_must_name_a_ratio():
    risks = ["Market competition may slow growth", "Debt to equity is 1.8, above the sell line"]
    assert risks_without_ratio(risks, RATIO_FUNCS) == ["Market competition may slow growth"]


def test_ratio_names_match_whole_words_only():
    # 'pe' must not match inside 'People'
    assert risks_without_ratio(["People may leave"], RATIO_FUNCS) == ["People may leave"]
