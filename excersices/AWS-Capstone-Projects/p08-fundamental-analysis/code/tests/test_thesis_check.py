"""PM thesis check (28 Nov): numbers in the thesis must be ones the metrics hold, and number words count with a unit."""

import asyncio
import copy
import json

from app.budget import RunBudget
from app.graph import build_graph
from tests.fakes import ScriptedFakeChatModel


def run_with_thesis(company_payload, scripted_replies, thesis: str, changes: list[str]):
    script = copy.deepcopy(scripted_replies)
    script["portfolio_manager"] = json.dumps({"thesis": thesis, "what_would_change_our_mind": changes})
    fake = ScriptedFakeChatModel(script=script)
    return asyncio.run(build_graph(fake, RunBudget()).ainvoke({"company": company_payload}))["portfolio"]


def test_a_thesis_with_a_number_the_metrics_do_not_hold_is_dropped(company_payload, scripted_replies):
    view = run_with_thesis(company_payload, scripted_replies, "Margins reach 45 percent.", ["Cash runs short."])
    assert view.thesis is None
    assert view.pm_error == "thesis number not in the metrics: 45"
    assert view.rating is not None  # the rule-based view is kept


def test_a_number_word_with_a_unit_in_the_thesis_is_checked(company_payload, scripted_replies):
    view = run_with_thesis(company_payload, scripted_replies, "Margins fell forty-five percent.", ["Cash runs short."])
    assert view.pm_error == "thesis number not in the metrics: forty-five"


def test_the_change_of_mind_lines_are_checked_too(company_payload, scripted_replies):
    view = run_with_thesis(company_payload, scripted_replies, "Valuation is fair.", ["Margin below 99 percent."])
    assert view.pm_error == "thesis number not in the metrics: 99"


def test_a_thesis_that_only_quotes_held_numbers_passes(company_payload, scripted_replies):
    view = run_with_thesis(company_payload, scripted_replies, "Gross margin is 40 percent in 2025.", ["Cash runs short."])
    assert view.pm_error is None
    assert view.thesis is not None
