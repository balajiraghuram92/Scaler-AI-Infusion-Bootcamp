"""Earnings surprise (site 2.5) and the self-consistency vote. Offline: scripted replies, no network."""

from decimal import Decimal

import pytest

from bots.finance_agent.finance.consistency import majority, parse_final, self_consistency
from bots.finance_agent.finance.surprise import surprise_label, surprise_pct
from tests.finance_agent.helpers import scripted


def test_the_site_example_is_a_beat_of_about_four_percent():
    assert surprise_pct(Decimal("1.25"), Decimal("1.20")) == Decimal("4.17")


def test_a_miss_is_negative():
    assert surprise_pct(Decimal("1.10"), Decimal("1.20")) == Decimal("-8.33")


def test_the_label_follows_the_sign():
    labels = [surprise_label(surprise_pct(actual, Decimal("1.20")))
              for actual in (Decimal("1.25"), Decimal("1.10"), Decimal("1.20"))]
    assert labels == ["beat", "miss", "in line"]


def test_a_zero_consensus_and_floats_fail_fast():
    with pytest.raises(ValueError, match="above zero"):
        surprise_pct(Decimal("1"), Decimal("0"))
    with pytest.raises(ValueError, match="Decimal"):
        surprise_pct(1.25, Decimal("1.20"))


def test_parse_final_reads_the_last_line():
    assert parse_final("Margins fell, but guidance rose.\nFINAL: Positive surprise") == "Positive surprise"


def test_a_reply_without_a_final_line_fails_fast():
    with pytest.raises(ValueError, match="FINAL"):
        parse_final("I think it is positive.")


def test_a_final_line_with_no_label_fails():
    with pytest.raises(ValueError, match="no label"):
        parse_final("reasoning\nFINAL:   ")


def test_majority_needs_a_strict_winner():
    assert majority(["Positive surprise"] * 3 + ["Neutral surprise"] * 2) == "Positive surprise"
    assert majority(["A", "A", "B", "B", "C"]) is None
    with pytest.raises(ValueError):
        majority([])


def test_self_consistency_runs_every_path_and_takes_the_majority():
    replies = [
        "step\nFINAL: Positive surprise",
        "step\nFINAL: Neutral surprise",
        "step\nFINAL: Positive surprise",
        "step\nFINAL: Positive surprise",
        "step\nFINAL: Neutral surprise",
    ]
    winner, labels = self_consistency(scripted(*replies), "classify this", paths=5)
    assert winner == "Positive surprise"
    assert labels == [
        "Positive surprise", "Neutral surprise", "Positive surprise", "Positive surprise", "Neutral surprise",
    ]


def test_a_tie_returns_no_winner_so_the_caller_decides():
    replies = [f"x\nFINAL: {label}" for label in ("A", "A", "B", "B", "C")]
    winner, _ = self_consistency(scripted(*replies), "classify", paths=5)
    assert winner is None
