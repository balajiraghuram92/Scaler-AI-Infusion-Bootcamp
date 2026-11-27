"""Hedge tree (site 6.7, the 13-call variant): scripted replies make exactly 13 calls, the beam keeps the two best hedges,
an unreadable score counts as zero, and a partial lot of options is refused."""

import json
from decimal import Decimal

import pytest

from app.hedge.task import NVDA_HEDGE, contracts_needed
from app.hedge.tot import run_hedge_tree
from tests.fakes import scripted

NAMES = ["Weekly puts", "Put spread", "Covered calls", "SMH puts"]


def _options(names: list[str]) -> str:
    return json.dumps({"candidates": [{"name": n, "rationale": f"{n} rationale"} for n in names]})


def _score(value: float) -> str:
    return json.dumps({"score": value, "reasoning": "scripted"})


def _script(hedge_scores=(3, 9, 7, 2), sizing_scores=((4, 8, 5), (6, 9, 2))) -> list[str]:
    replies = [_options(NAMES)] + [_score(s) for s in hedge_scores]
    for parent, scores in zip([NAMES[1], NAMES[2]], sizing_scores):
        replies.append(_options([f"{parent} sizing {i}" for i in range(3)]))
        replies += [_score(s) for s in scores]
    return replies


def test_the_tree_makes_exactly_thirteen_calls() -> None:
    run = run_hedge_tree(NVDA_HEDGE, scripted(_script()))
    assert run.llm_calls == 13  # 1 proposal, 4 scores, then per kept hedge 1 proposal and 3 scores


def test_the_beam_keeps_the_two_best_hedges_each_with_its_best_sizing() -> None:
    run = run_hedge_tree(NVDA_HEDGE, scripted(_script()))
    assert [hedge["name"] for hedge in run.kept] == ["Put spread", "Covered calls"]
    assert run.kept[0]["best_sizing"]["name"] == "Put spread sizing 1"  # score 8 beats 4 and 5
    assert run.kept[1]["best_sizing"]["name"] == "Covered calls sizing 1"  # score 9 beats 6 and 2


def test_an_unreadable_score_counts_as_zero_and_the_run_goes_on() -> None:
    replies = _script()
    replies[2] = "no json here"  # the score for "Put spread" is unreadable
    run = run_hedge_tree(NVDA_HEDGE, scripted(replies))
    assert [hedge["name"] for hedge in run.kept] == ["Covered calls", "Weekly puts"]  # Put spread drops to 0
    assert run.llm_calls == 13


def test_a_desk_position_of_5000_shares_needs_fifty_contracts() -> None:
    assert NVDA_HEDGE.position_value == Decimal("5000000")
    assert contracts_needed(NVDA_HEDGE.shares) == 50
    with pytest.raises(ValueError, match="100-share"):
        contracts_needed(5050)  # a partial lot cannot be covered by whole contracts
