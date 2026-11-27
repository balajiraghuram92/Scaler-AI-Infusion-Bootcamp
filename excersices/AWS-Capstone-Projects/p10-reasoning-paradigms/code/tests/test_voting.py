"""Majority vote: the site's 5-0, 4-1 and 3-2 readings, and the rule that a tie is always reviewed."""

import pytest

from app.core.voting import REVIEW_THRESHOLD, majority


def test_five_to_zero_needs_no_review() -> None:
    vote = majority(["HOLD"] * 5)
    assert vote.winner == "HOLD"
    assert vote.agreement == 1.0
    assert vote.needs_human_review is False


def test_four_to_one_is_a_clear_majority() -> None:
    vote = majority(["BUY", "BUY", "BUY", "BUY", "SELL"])
    assert vote.agreement == pytest.approx(0.8)
    assert vote.needs_human_review is False  # 0.8 is not below the 0.8 threshold


def test_three_to_two_is_ambiguous_and_goes_to_a_human() -> None:
    vote = majority(["HOLD", "SELL", "HOLD", "SELL", "HOLD"])
    assert vote.winner == "HOLD"
    assert vote.counts == {"HOLD": 3, "SELL": 2}
    assert vote.agreement == 0.6
    assert vote.needs_human_review is True


def test_a_tie_is_always_reviewed() -> None:
    vote = majority(["A", "B", "A", "B"])
    assert vote.agreement == 0.5
    assert vote.needs_human_review is True


def test_empty_vote_is_refused() -> None:
    with pytest.raises(ValueError, match="no valid votes"):
        majority([])


def test_threshold_is_point_eight() -> None:
    assert REVIEW_THRESHOLD == 0.8
