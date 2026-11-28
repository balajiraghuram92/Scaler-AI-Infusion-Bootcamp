"""Ratio arithmetic and the bank's liquidity rules (sections 2.1 to 2.3 and 3.2), using the site's worked numbers."""

from decimal import Decimal

import pytest

from app.tools.finance_math import concentration_finding, current_ratio, liquidity_findings, quick_ratio


def test_quick_ratio_matches_the_site_worked_example():
    # (498.0 - 119.8) / 307.4 = 1.2303..., so 1.23 at year-end 2024
    assert quick_ratio(Decimal("498.0"), Decimal("119.8"), Decimal("307.4")) == Decimal("1.23")


def test_current_ratio_matches_the_site_worked_example():
    assert current_ratio(Decimal("498.0"), Decimal("307.4")) == Decimal("1.62")


def test_zero_liabilities_are_rejected():
    with pytest.raises(ValueError, match="positive"):
        quick_ratio(Decimal("10"), Decimal("1"), Decimal("0"))


def test_a_compliant_issuer_has_no_findings():
    # Q3 quick ratio 1.18, current ratio 1.58, net debt to EBITDA 0.29x (site figures)
    assert liquidity_findings(Decimal("1.18"), Decimal("1.58"), Decimal("0.29")) == []


def test_a_quick_ratio_below_one_fails_policy_2_1():
    findings = liquidity_findings(Decimal("0.95"), Decimal("1.60"), Decimal("0.29"))
    assert len(findings) == 1 and "policy 2.1" in findings[0]


def test_a_current_ratio_below_1_25_is_prohibited_and_between_is_an_exception():
    assert "prohibited" in liquidity_findings(Decimal("1.18"), Decimal("1.20"), Decimal("0.29"))[0]
    # Exactly 1.25 is not below 1.25, so it needs an exception rather than a prohibition.
    assert "exception" in liquidity_findings(Decimal("1.18"), Decimal("1.25"), Decimal("0.29"))[0]


def test_leverage_above_3_0x_fails_policy_2_3():
    assert "policy 2.3" in liquidity_findings(Decimal("1.18"), Decimal("1.58"), Decimal("3.4"))[0]


def test_customer_concentration_above_40_percent_needs_enhanced_due_diligence():
    assert concentration_finding(Decimal("41")) is not None
    assert concentration_finding(Decimal("40")) is None
