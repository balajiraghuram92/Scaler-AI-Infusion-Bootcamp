"""Each paradigm, with a scripted model, reaches the key and makes exactly the expected number of LLM calls."""

import json

import pytest

from app.core.schemas import AnswerKey, Task
from app.core.scoring import score_answer
from app.paradigms import PARADIGMS
from app.paradigms.tree_of_thoughts import top_k
from tests.fakes import (
    ACCEPT,
    EXPECTED_CALLS,
    REVISE,
    key_ids,
    perfect_answer,
    plan_script,
    react_script,
    scripted,
    script_for,
    wrong_answer,
)


def _total(answer, key: AnswerKey) -> float:
    return score_answer(answer, key).total


@pytest.mark.parametrize("name", sorted(PARADIGMS))
def test_reaches_key_with_expected_calls(name: str, task: Task, key: AnswerKey) -> None:
    result = PARADIGMS[name](task, scripted(script_for(name, key)))
    assert result.paradigm == name
    assert _total(result.answer, key) == 1.0
    assert result.llm_calls == EXPECTED_CALLS[name]
    assert result.input_tokens_estimate > 0
    assert result.output_tokens_estimate > 0
    assert result.latency_ms >= 0


def test_direct_unparseable_reply_scores_zero(task: Task, key: AnswerKey) -> None:
    result = PARADIGMS["direct"](task, scripted(["I am not sure which company is first."]))
    assert result.answer is None
    assert _total(result.answer, key) == 0.0
    assert result.llm_calls == 1


def test_chain_of_thought_reads_only_the_final_line(task: Task, key: AnswerKey) -> None:
    decoy = json.dumps({"ranking": ["QBRX"], "calls": {}})
    reply = f"Draft notes: {decoy}\nFINAL: {perfect_answer(key)}"
    result = PARADIGMS["chain_of_thought"](task, scripted([reply]))
    assert _total(result.answer, key) == 1.0


def test_self_refine_revises_until_accepted(task: Task, key: AnswerKey) -> None:
    replies = [wrong_answer(key), REVISE, perfect_answer(key), ACCEPT]
    result = PARADIGMS["self_refine"](task, scripted(replies))
    assert result.llm_calls == 4
    assert _total(result.answer, key) == 1.0


def test_self_refine_stops_after_two_rounds(task: Task, key: AnswerKey) -> None:
    replies = [wrong_answer(key), REVISE, wrong_answer(key), REVISE, perfect_answer(key)]
    result = PARADIGMS["self_refine"](task, scripted(replies))
    assert result.llm_calls == 5
    assert _total(result.answer, key) == 1.0


def test_self_refine_unreadable_critic_counts_as_revise(task: Task, key: AnswerKey) -> None:
    replies = [perfect_answer(key), "looks fine to me", perfect_answer(key), ACCEPT]
    result = PARADIGMS["self_refine"](task, scripted(replies))
    assert result.steps[1] == "critique 1: revise"
    assert result.llm_calls == 4
    assert _total(result.answer, key) == 1.0


def test_react_unknown_tool_is_an_observation_not_a_crash(task: Task, key: AnswerKey) -> None:
    bogus = json.dumps({"thought": "try a tool that does not exist", "action": "bogus_tool", "action_input": {}})
    replies = [bogus, *react_script(key_ids(key), perfect_answer(key))]
    result = PARADIGMS["react"](task, scripted(replies))
    assert result.steps[0] == "1: bogus_tool"
    assert result.llm_calls == 12
    assert _total(result.answer, key) == 1.0


def test_react_unreadable_reply_is_a_failed_step_not_a_crash(task: Task, key: AnswerKey) -> None:
    replies = ["I think QBRX comes first, no JSON here.", *react_script(key_ids(key), perfect_answer(key))]
    result = PARADIGMS["react"](task, scripted(replies))
    assert result.steps[0] == "1: unreadable reply"
    assert result.llm_calls == 12
    assert _total(result.answer, key) == 1.0


def test_react_invalid_final_is_a_failed_step(task: Task, key: AnswerKey) -> None:
    bad_final = json.dumps({"thought": "done", "final": {"ranking": "QBRX", "calls": {}}})
    replies = [bad_final, *react_script(key_ids(key), perfect_answer(key))]
    result = PARADIGMS["react"](task, scripted(replies))
    assert result.steps[0] == "1: invalid final"
    assert result.llm_calls == 12
    assert _total(result.answer, key) == 1.0


def test_react_stops_at_step_limit(task: Task, key: AnswerKey) -> None:
    looping = json.dumps(
        {"thought": "still looking", "action": "surprise_pct", "action_input": {"company_id": "QBRX"}}
    )
    result = PARADIGMS["react"](task, scripted([looping] * 12))
    assert result.answer is None
    assert result.llm_calls == 12
    assert result.steps[-1].startswith("error")


def test_reflexion_retries_with_a_lesson(task: Task, key: AnswerKey) -> None:
    replies = [wrong_answer(key), "Check the surprise order before ranking.", perfect_answer(key)]
    result = PARADIGMS["reflexion"](task, scripted(replies))
    assert result.llm_calls == 3
    assert _total(result.answer, key) == 1.0
    assert any(step.startswith("attempt 1: fail") for step in result.steps)
    assert any(step.startswith("reflection 1") for step in result.steps)


def test_reflexion_gives_up_after_three_attempts(task: Task, key: AnswerKey) -> None:
    replies = [wrong_answer(key), "lesson one", wrong_answer(key), "lesson two", wrong_answer(key)]
    result = PARADIGMS["reflexion"](task, scripted(replies))
    assert result.llm_calls == 5
    assert _total(result.answer, key) == 0.5


def test_tot_bad_scores_fall_back_to_order(task: Task, key: AnswerKey) -> None:
    replies = [
        json.dumps({"thoughts": ["a", "b", "c"]}),
        json.dumps({"scores": [1]}),  # wrong length: every option scores 0
        perfect_answer(key),  # expansion of the first kept option
        wrong_answer(key),  # expansion of the second kept option
        json.dumps({"scores": [1]}),  # wrong length again: the first leaf is kept
    ]
    result = PARADIGMS["tree_of_thoughts"](task, scripted(replies))
    assert result.llm_calls == 5
    assert _total(result.answer, key) == 1.0


def test_top_k_breaks_ties_by_position() -> None:
    assert top_k(["a", "b", "c"], [5.0, 5.0, 5.0], 2) == ["a", "b"]


def test_top_k_orders_by_score_first() -> None:
    assert top_k(["a", "b", "c"], [1.0, 9.0, 9.0], 2) == ["b", "c"]


def test_plan_execute_fixes_a_bad_plan(task: Task, key: AnswerKey) -> None:
    first = key_ids(key)[0]
    bad_plan = json.dumps(
        {
            "steps": [
                {"company_id": "ZZZZ", "goal": "x"},
                {"company_id": first, "goal": "x"},
                {"company_id": first, "goal": "x"},
            ]
        }
    )
    result = PARADIGMS["plan_execute"](task, scripted(plan_script(key, bad_plan)))
    assert result.llm_calls == 7
    assert _total(result.answer, key) == 1.0
    assert any("unknown" in step for step in result.steps)
    assert any("duplicate" in step for step in result.steps)
    assert sum(step.startswith("executed") for step in result.steps) == 5


def test_plan_execute_unreadable_plan_falls_back(task: Task, key: AnswerKey) -> None:
    result = PARADIGMS["plan_execute"](task, scripted(plan_script(key, "not a plan")))
    assert result.llm_calls == 7
    assert any("plan unreadable" in step for step in result.steps)
    assert _total(result.answer, key) == 1.0
