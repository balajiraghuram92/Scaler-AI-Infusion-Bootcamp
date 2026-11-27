"""CRITIC: claims checked in code against the source, only the failed parts corrected, at most two corrections."""

import json

from app.core.schemas import AnswerKey, Task
from app.core.scoring import score_answer
from app.paradigms import PARADIGMS
from tests.fakes import SURPRISE, claimed_answer, perfect_answer, scripted, wrong_answer

RUN = PARADIGMS["critic"]


def test_clean_first_draft_takes_one_call(task: Task, key: AnswerKey) -> None:
    result = RUN(task, scripted([claimed_answer(key)]))
    assert result.llm_calls == 1
    assert score_answer(result.answer, key).total == 1.0
    assert result.steps == ["draft", "check 0: clean"]


def test_a_wrong_number_is_corrected_once(task: Task, key: AnswerKey) -> None:
    wrong_claim = claimed_answer(key, {**SURPRISE, "QBRX": "7.00"})  # the source says 8.00
    result = RUN(task, scripted([wrong_claim, claimed_answer(key)]))
    assert result.llm_calls == 2
    assert score_answer(result.answer, key).total == 1.0
    assert result.steps == ["draft", "check 0: 1 issue(s)", "correct 1", "check 1: clean"]


def test_a_ranking_out_of_surprise_order_is_caught_in_code(task: Task, key: AnswerKey) -> None:
    draft = _with_claims(wrong_answer(key))  # the claims are right, the order is wrong
    result = RUN(task, scripted([draft, claimed_answer(key)]))
    assert result.llm_calls == 2
    assert result.steps[1] == "check 0: 1 issue(s)"
    assert score_answer(result.answer, key).total == 1.0


def test_a_draft_with_no_json_is_missing_every_claim(task: Task, key: AnswerKey) -> None:
    result = RUN(task, scripted(["I think QBRX is first.", claimed_answer(key)]))
    assert result.llm_calls == 2
    assert result.steps[1] == "check 0: 5 issue(s)"
    assert score_answer(result.answer, key).total == 1.0


def test_gives_up_after_two_corrections_and_returns_the_last_draft(task: Task, key: AnswerKey) -> None:
    wrong_claim = claimed_answer(key, {**SURPRISE, "QBRX": "7.00"})
    result = RUN(task, scripted([wrong_claim, wrong_claim, wrong_claim]))
    assert result.llm_calls == 3  # draft, correction 1, correction 2, and no fourth call
    assert any(step.startswith("gave up after 2 corrections") for step in result.steps)
    assert result.answer is not None  # the last draft is returned, with the give-up note in the steps


def test_perfect_plain_answer_without_claims_is_missing_the_claims(task: Task, key: AnswerKey) -> None:
    result = RUN(task, scripted([perfect_answer(key), claimed_answer(key)]))
    assert result.steps[1] == "check 0: 5 issue(s)"
    assert result.llm_calls == 2


def _with_claims(draft: str) -> str:
    obj = json.loads(draft)
    obj["surprise_pct"] = dict(SURPRISE)
    return json.dumps(obj)
