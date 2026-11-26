"""Scoring: perfect answers, tie rules, the cost of one swap, missing companies."""

import pytest

from app.core.schemas import AnswerKey, DeskAnswer
from app.core.scoring import call_score, ranking_score, score_answer
from tests.fakes import key_ids


def _answer(ranking: list[str], calls: dict[str, str]) -> DeskAnswer:
    return DeskAnswer(ranking=ranking, calls=calls)


def test_perfect_answer_scores_one(key: AnswerKey) -> None:
    score = score_answer(_answer(key_ids(key), dict(key.calls)), key)
    assert score.ranking == 1.0
    assert score.calls == 1.0
    assert score.total == 1.0
    assert score.notes == []


def test_either_order_inside_a_key_tie_scores_one(key: AnswerKey) -> None:
    calls = dict(key.calls)
    for ranking in (
        ["QBRX", "ZHLF", "MRDK", "TQNL", "KSTQ"],
        ["QBRX", "ZHLF", "TQNL", "MRDK", "KSTQ"],
    ):
        assert score_answer(_answer(ranking, calls), key).ranking == 1.0


def test_one_swap_of_untied_companies_costs_one_pair(key: AnswerKey) -> None:
    ranking = ["ZHLF", "QBRX", "MRDK", "TQNL", "KSTQ"]
    assert ranking_score(ranking, key.ranking) == pytest.approx(8 / 9)


def test_missing_company_zeroes_the_ranking(key: AnswerKey) -> None:
    score = score_answer(_answer(["QBRX", "ZHLF", "MRDK", "TQNL"], dict(key.calls)), key)
    assert score.ranking == 0.0
    assert any("permutation" in note for note in score.notes)


def test_repeated_company_zeroes_the_ranking(key: AnswerKey) -> None:
    ranking = ["QBRX", "QBRX", "MRDK", "TQNL", "KSTQ"]
    assert ranking_score(ranking, key.ranking) == 0.0


def test_all_tied_key_gives_full_ranking_credit() -> None:
    key = AnswerKey(
        ranking=[["A", "B", "C"]],
        calls={"A": "Neutral", "B": "Neutral", "C": "Neutral"},
    )
    assert ranking_score(["C", "A", "B"], key.ranking) == 1.0


def test_one_wrong_call_costs_a_fifth_of_the_call_score(key: AnswerKey) -> None:
    calls = dict(key.calls)
    calls["ZHLF"] = "Neutral"
    assert call_score(calls, key.calls) == pytest.approx(0.8)


def test_no_answer_scores_zero(key: AnswerKey) -> None:
    score = score_answer(None, key)
    assert score.total == 0.0
    assert score.notes == ["no valid answer"]
