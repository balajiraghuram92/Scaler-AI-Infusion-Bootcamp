"""PM caps (28 Nov): 3% single-name cap, 60% volatility ceiling, 60% total-exposure cap. All Python, no prompt."""

from decimal import Decimal

import pytest

from app.committee.risk import DEFAULT_LIMITS, assess_risk
from app.committee.sizing import size_position

D = Decimal


def test_default_limits_are_the_decided_values():
    assert DEFAULT_LIMITS.max_position_pct == D("3")
    assert DEFAULT_LIMITS.max_volatility_pct == D("60")
    assert DEFAULT_LIMITS.max_total_exposure_pct == D("60")


def test_total_exposure_breach_counts_the_new_position(companies):
    assert assess_risk(companies["LDG"], D("2"), current_exposure_pct=D("58")).passed is True
    report = assess_risk(companies["LDG"], D("2"), current_exposure_pct=D("59"))
    assert report.breaches == ["TOTAL_EXPOSURE_ABOVE_60_PCT"]


def test_sizing_uses_only_the_headroom_left_in_the_book():
    assert size_position(D("1"), D("3"), D("20"), current_exposure_pct=D("58")) == D("2.0")
    assert size_position(D("1"), D("3"), D("20"), current_exposure_pct=D("60")) == D("0.0")


def test_negative_exposure_is_refused():
    with pytest.raises(ValueError):
        size_position(D("1"), D("2"), D("20"), current_exposure_pct=D("-1"))
