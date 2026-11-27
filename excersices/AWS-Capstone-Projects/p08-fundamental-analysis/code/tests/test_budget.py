"""Per-run USD cap (28 Nov). Offline: fake replies carry usage_metadata, so the spend is real arithmetic."""

import asyncio
import copy
import json
from decimal import Decimal

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from app.analysts import ANALYSTS, analyst_report
from app.budget import BudgetExceeded, RunBudget
from app.narrative import LLMAnalystJSON, ask_json, usage_tokens
from app.schemas import CompanyFinancials

NARRATIVE = json.dumps({"narrative": "Margins held.", "key_points": ["Gross margin 40 percent."]})


def metered(text: str, input_tokens: int, output_tokens: int) -> AIMessage:
    return AIMessage(content=text, usage_metadata={
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
        },
    )


def test_the_cap_must_be_positive():
    with pytest.raises(ValueError):
        RunBudget(cap_usd=Decimal("0"))


def test_one_thousand_input_tokens_at_the_small_tier_cost_a_fortieth_of_a_cent():
    budget = RunBudget()
    budget.charge(1000, 0)  # 1000 x 0.25 / 1,000,000
    assert budget.spent == Decimal("0.00025")
    assert budget.calls == 1


def test_a_run_over_the_cap_is_refused_before_the_next_call():
    budget = RunBudget(cap_usd=Decimal("0.001"))
    budget.charge(10_000, 0)  # 0.0025 USD, above the cap
    with pytest.raises(BudgetExceeded, match="run stopped"):
        budget.check()


def test_ask_json_charges_the_reply_and_refuses_the_next_call_over_the_cap():
    budget = RunBudget(cap_usd=Decimal("0.0004"))
    fake = GenericFakeChatModel(messages=iter([metered(NARRATIVE, 1000, 100), metered(NARRATIVE, 1, 1)]))
    first = asyncio.run(ask_json(fake, "system", "user", LLMAnalystJSON, budget))
    assert first.narrative == "Margins held."
    assert budget.spent == Decimal("0.00045")  # (1000 x 0.25 + 100 x 2) / 1,000,000
    with pytest.raises(BudgetExceeded):
        asyncio.run(ask_json(fake, "system", "user", LLMAnalystJSON, budget))


def test_a_reply_with_no_usage_counts_as_zero_tokens():
    assert usage_tokens(AIMessage(content="x")) == (0, 0)


def test_an_analyst_stopped_by_the_budget_becomes_an_error_report(company_payload):
    budget = RunBudget(cap_usd=Decimal("0.001"))
    budget.spent = Decimal("0.002")  # the run is already over its cap
    state = {"financials": CompanyFinancials.model_validate(company_payload), "input_error": None}
    fake = GenericFakeChatModel(messages=iter([]))  # no call may reach the model
    report = asyncio.run(analyst_report(ANALYSTS[0], state, fake, budget))
    assert report.status == "error"
    assert report.error.startswith("narrative failed: BudgetExceeded")


def test_six_fixture_calls_stay_far_under_the_default_cap():
    budget = RunBudget()
    for _ in range(6):  # five lenses and the PM, at a generous 1,500 in and 300 out each
        budget.charge(1500, 300)
    assert budget.spent < budget.cap_usd
    assert budget.calls == 6
