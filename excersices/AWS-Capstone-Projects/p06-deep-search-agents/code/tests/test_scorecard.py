"""P7. Scorecard on the NimbusPay gold case: the agent scores perfectly, and the scorecard catches a validation-off leak."""
import asyncio

from app.evals.scorecard import score_run
from app.run import run_research
from tests.fakes import make_deps


def test_the_full_agent_scores_perfectly_on_the_gold_case(brief, gold):
    result = asyncio.run(run_research(brief, make_deps()))
    card = score_run(result, gold)
    assert card.field_accuracy == 1.0
    assert card.history_recall == 1.0
    assert card.citation_support == 1.0
    assert card.conflict_recall == 1.0
    assert card.forbidden_hits == ()
    assert card.overconfident_errors == ()


def test_the_scorecard_reports_cost(brief, gold):
    result = asyncio.run(run_research(brief, make_deps()))
    card = score_run(result, gold)
    assert card.tool_calls == result.searches + result.pages
    assert card.tokens == 10200  # 28 Nov: includes the plan review call (600 tokens)


def test_the_ablation_without_validation_leaks_the_look_alike(brief, gold):
    result = asyncio.run(run_research(brief, make_deps(validate=False)))
    card = score_run(result, gold)
    assert "daniel hughes" in card.forbidden_hits
    assert card.field_accuracy < 1.0
