"""Negotiation: the cap always holds, agreement is reached by conceding half the gap, and no agreement hands the
risk officer's number to a person (needs_review)."""

from decimal import Decimal

import pytest

from app.committee.negotiation import negotiate

D = Decimal


def test_pm_concedes_until_the_sizes_agree_and_the_cap_holds():
    result = negotiate(D("4"), D("2"), cap_pct=D("3"), max_rounds=6, tolerance=D("0.1"))
    assert result["agreed"] is True
    assert D(result["size_pct"]) <= D("3")
    assert result["rounds"] >= 2  # 4 -> 3 -> 2.5 -> ... needs more than one concession


def test_no_agreement_in_the_round_limit_uses_the_risk_number_and_asks_for_review():
    result = negotiate(D("10"), D("1"), cap_pct=D("5"), max_rounds=2, tolerance=D("0.01"))
    assert result["agreed"] is False
    assert result["needs_review"] is True
    assert result["size_pct"] == "1.0"


@pytest.mark.parametrize(("cap", "rounds"), [(D("0"), 3), (D("3"), 0)])
def test_bad_limits_are_refused(cap, rounds):
    with pytest.raises(ValueError):
        negotiate(D("2"), D("2"), cap_pct=cap, max_rounds=rounds)
