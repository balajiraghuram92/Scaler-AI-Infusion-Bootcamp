"""Scored fraud signals: each rule on its own case, the site's points, and the CLM-1019 total of 70."""

from datetime import date
from decimal import Decimal

import pytest

from app.domain.motor_fraud import (
    estimate_inflated,
    late_intimation,
    repeat_claimant,
    score_signals,
    unwitnessed_night,
)


def test_late_intimation_is_more_than_seven_days() -> None:
    loss = date(2026, 10, 1)
    assert late_intimation(loss, date(2026, 10, 8)) is False
    assert late_intimation(loss, date(2026, 10, 9)) is True


def test_estimate_inflated_is_above_140_percent() -> None:
    assert estimate_inflated(Decimal("140000"), Decimal("100000")) is False
    assert estimate_inflated(Decimal("140001"), Decimal("100000")) is True


def test_repeat_claimant_needs_two_claims_in_twelve_months() -> None:
    loss = date(2026, 10, 1)
    assert repeat_claimant([date(2026, 1, 1)], loss) is False
    assert repeat_claimant([date(2026, 1, 1), date(2026, 6, 1)], loss) is True
    assert repeat_claimant([date(2025, 1, 1), date(2026, 6, 1)], loss) is False  # one is older than 12 months


@pytest.mark.parametrize(
    ("time_text", "fir", "witness", "expected"),
    [("23:00", False, False, True), ("04:59", False, False, True), ("12:00", False, False, False),
     ("23:00", True, False, False), ("23:00", False, True, False)],
)
def test_unwitnessed_night_accident(time_text: str, fir: bool, witness: bool, expected: bool) -> None:
    assert unwitnessed_night(time_text, fir, witness) is expected


def test_clm_1019_scores_70_and_reaches_siu_inputs() -> None:
    # Site: WATCHLIST_GARAGE 25 + SURVEYOR_DOUBTS_CAUSE 20 + DOCUMENT_INCONSISTENCY (high) 25 = 70.
    result = score_signals(["WATCHLIST_GARAGE", "SURVEYOR_DOUBTS_CAUSE"], inconsistency_severity="high")
    assert result["score"] == 70


def test_unknown_signal_code_is_refused() -> None:
    with pytest.raises(ValueError):
        score_signals(["WATCHLIST_GARAGES"])
