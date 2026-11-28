"""P7. LLM judge: the reply must parse into eight scores between 1 and 5, plus a main failure and a fix."""
import asyncio

import pytest
from pydantic import ValidationError

from app.evals.judge import DIMENSIONS, JudgeScores, judge
from tests.fakes import KeyedFakeChatModel
from tests.loaders import load_replies


def test_the_scripted_judge_reply_parses():
    llm = KeyedFakeChatModel(replies=load_replies())
    scores = asyncio.run(judge(llm, "the brief", "# report"))
    assert isinstance(scores, JudgeScores)
    assert set(scores.scores) == set(DIMENSIONS)


def test_a_score_out_of_range_is_rejected():
    with pytest.raises(ValidationError):
        JudgeScores(scores={**{d: 3 for d in DIMENSIONS}, "planning_quality": 9}, main_failure="x", recommended_fix="y")


def test_a_missing_dimension_is_rejected():
    with pytest.raises(ValidationError):
        JudgeScores(scores={"planning_quality": 3}, main_failure="x", recommended_fix="y")
