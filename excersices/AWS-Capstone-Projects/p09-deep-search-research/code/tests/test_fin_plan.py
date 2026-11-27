"""Finance planner reply: JSON in, a validated plan out. Statuses are reset by code, and the prompt carries the rules."""
import json

import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from app.fin.models import TaskStatus
from app.fin.plan import PlanError, build_finance_plan_prompt, parse_finance_plan, plan_finance
from tests.fin_fakes import load_fixture

QUESTION = "Compare NVIDIA, AMD and Intel on growth, margins and risk."


def _reply() -> str:
    return json.dumps(load_fixture("fin_plan.json"))


def test_valid_reply_becomes_a_plan_with_question_attached():
    plan = parse_finance_plan(_reply(), QUESTION)
    assert plan.question == QUESTION
    assert len(plan.sub_tasks) == 7


def test_fenced_reply_is_accepted():
    plan = parse_finance_plan("```json\n" + _reply() + "\n```", QUESTION)
    assert len(plan.sub_tasks) == 7


def test_model_supplied_status_is_reset_to_pending():
    data = load_fixture("fin_plan.json")
    data["sub_tasks"][0]["status"] = "completed"  # the model must not mark work as done
    plan = parse_finance_plan(json.dumps(data), QUESTION)
    assert all(task.status == TaskStatus.PENDING for task in plan.sub_tasks)


@pytest.mark.parametrize("raw", ["", "   ", "Sure! Here are some tasks.", '{"sub_tasks": []}'])
def test_empty_prose_or_empty_plan_raises_plan_error(raw):
    with pytest.raises(PlanError):
        parse_finance_plan(raw, QUESTION)


def test_extra_keys_from_the_model_are_rejected():
    data = load_fixture("fin_plan.json")
    data["sub_tasks"][0]["max_cost_usd"] = 100  # not a field of the plan
    with pytest.raises(PlanError):
        parse_finance_plan(json.dumps(data), QUESTION)


def test_plan_error_text_holds_a_count_not_the_reply():
    with pytest.raises(PlanError) as info:
        parse_finance_plan("secret-looking text that is not json", QUESTION)
    assert "secret" not in str(info.value)


def test_prompt_carries_the_rules_and_the_problems_from_an_earlier_attempt():
    prompt = build_finance_plan_prompt(QUESTION, ["Task 2 failed: Fetch AMD revenue"])
    assert "dependencies" in prompt and "synthesis task" in prompt
    assert "Fetch AMD revenue" in prompt


def test_prompt_asks_for_a_ticker_on_company_tasks():
    assert "ticker" in build_finance_plan_prompt(QUESTION, [])


def test_a_ticker_on_a_task_is_kept_by_the_parser():
    data = load_fixture("fin_plan.json")
    data["sub_tasks"][1]["ticker"] = "AMD"
    plan = parse_finance_plan(json.dumps(data), QUESTION)
    assert plan.sub_tasks[1].ticker == "AMD"
    assert plan.sub_tasks[0].ticker is None


def test_plan_finance_uses_the_injected_model():
    llm = FakeListChatModel(responses=[_reply()])
    plan = plan_finance(llm, QUESTION)
    assert plan.sub_tasks[5].dependencies == [1, 2, 3]
