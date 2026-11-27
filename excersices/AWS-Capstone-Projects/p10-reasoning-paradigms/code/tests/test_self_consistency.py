"""Self-consistency: five samples, a vote per field, unreadable paths dropped, split votes flagged."""

import json

from app.core.schemas import AnswerKey, Task
from app.core.scoring import score_answer
from app.paradigms import PARADIGMS
from tests.fakes import key_ids, perfect_answer, scripted, wrong_answer

RUN = PARADIGMS["self_consistency"]


def _total(answer, key: AnswerKey) -> float:
    return score_answer(answer, key).total


def test_five_agreeing_paths_reach_the_key(task: Task, key: AnswerKey) -> None:
    result = RUN(task, scripted([perfect_answer(key)] * 5))
    assert result.llm_calls == 5
    assert _total(result.answer, key) == 1.0
    assert not any(step.startswith("review") for step in result.steps)


def test_three_to_two_ranking_split_is_flagged_and_the_majority_wins(task: Task, key: AnswerKey) -> None:
    replies = [perfect_answer(key), wrong_answer(key), perfect_answer(key), wrong_answer(key), perfect_answer(key)]
    result = RUN(task, scripted(replies))
    assert result.llm_calls == 5
    assert _total(result.answer, key) == 1.0
    assert any(step.startswith("review: ranking split") for step in result.steps)


def test_an_unreadable_path_is_dropped_not_counted(task: Task, key: AnswerKey) -> None:
    replies = ["I cannot decide.", perfect_answer(key), perfect_answer(key), perfect_answer(key), perfect_answer(key)]
    result = RUN(task, scripted(replies))
    assert result.llm_calls == 5
    assert "path 1: unreadable" in result.steps
    assert _total(result.answer, key) == 1.0


def test_a_four_to_one_call_split_wins_without_review(task: Task, key: AnswerKey) -> None:
    flipped = dict(key.calls)
    flipped["ZHLF"] = "Neutral"  # one of five paths makes a different call for ZHLF
    odd = json.dumps({"ranking": key_ids(key), "calls": flipped})
    replies = [perfect_answer(key)] * 4 + [odd]
    result = RUN(task, scripted(replies))
    assert _total(result.answer, key) == 1.0
    assert not any(step.startswith("review: ZHLF") for step in result.steps)  # 4 of 5 is a clear majority


def test_no_readable_path_gives_no_answer(task: Task) -> None:
    result = RUN(task, scripted(["no json here"] * 5))
    assert result.answer is None
    assert result.steps[-1].startswith("error")
    assert result.llm_calls == 5
