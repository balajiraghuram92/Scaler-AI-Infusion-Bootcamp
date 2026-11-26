"""Planner: the reply must be JSON that validates as ResearchPlan (one to five sub-questions)."""
import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from app.graph.plan import PlanError, parse_plan, plan_research
from tests.fakes import make_reply


def test_valid_json_becomes_a_plan(scripted):
    plan = parse_plan(make_reply(scripted["plan_two"]))
    assert len(plan.sub_questions) == 2


def test_fenced_json_is_accepted():
    raw = '```json\n{"sub_questions": ["What is the Q3 guidance?"]}\n```'
    assert parse_plan(raw).sub_questions == ["What is the Q3 guidance?"]


def test_more_than_five_sub_questions_is_rejected(scripted):
    with pytest.raises(PlanError):
        parse_plan(make_reply(scripted["plan_six_invalid"]))


def test_prose_instead_of_json_is_rejected():
    with pytest.raises(PlanError):
        parse_plan("Sure! Here are some sub-questions.")


def test_plan_research_calls_the_injected_model(scripted):
    llm = FakeListChatModel(responses=[make_reply(scripted["plan_two"])])
    plan = plan_research(llm, "Is Harbourline credible?", max_questions=5)
    assert plan.sub_questions[0].startswith("What Q3")
