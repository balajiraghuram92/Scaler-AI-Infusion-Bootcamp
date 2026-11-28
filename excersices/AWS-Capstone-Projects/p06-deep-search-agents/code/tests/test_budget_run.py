"""P6. Budget in a run: the clock, the search cap, the page cap and the token quota stop a run and say so in the report."""
import asyncio

from app.budget import STOP_PAGE_CAP, STOP_SEARCH_CAP, STOP_TOKEN_CAP, STOP_WALL_CLOCK, Budget
from app.run import run_research
from tests.fakes import ScriptedClock, make_deps


def test_wall_clock_spent_before_planning_means_no_search(brief):
    deps = make_deps(budget=Budget(timeout_s=60.0), clock=ScriptedClock([0.0], after=100.0))
    result = asyncio.run(run_research(brief, deps))
    assert deps.search.calls == []
    assert result.status == "stopped_early"
    assert STOP_WALL_CLOCK in result.stop_reasons
    assert "Status: stopped early: wall-clock limit" in result.report_md


def test_wall_clock_spent_mid_run_skips_the_searches_and_the_narrative(brief):
    deps = make_deps(budget=Budget(timeout_s=60.0), clock=ScriptedClock([0.0, 10.0], after=70.0))
    result = asyncio.run(run_research(brief, deps))
    assert deps.search.calls == []
    assert result.status == "stopped_early"
    assert "Not written: the wall-clock limit was spent" in result.report_md
    assert all(v.verdict == "unknown" for v in result.verdicts)


def test_search_cap_cuts_the_plan_and_says_so(brief):
    deps = make_deps(budget=Budget(max_searches=2))
    result = asyncio.run(run_research(brief, deps))
    assert len(deps.search.calls) == 2
    assert STOP_SEARCH_CAP in result.stop_reasons
    # cap_checks keeps the highest-priority checks (app/graph/plan.py), so the note says "highest priority", not "first"
    assert any(note.startswith("planner proposed 5 checks; kept the 2") for note in result.budget_notes)
    assert result.status == "stopped_early"


def test_page_cap_trims_the_reads_and_says_so(brief):
    deps = make_deps(budget=Budget(max_pages=10))
    result = asyncio.run(run_research(brief, deps))
    assert len(deps.fetch.calls) <= 10
    assert STOP_PAGE_CAP in result.stop_reasons
    assert any(note.startswith("page cap:") for note in result.budget_notes)
    assert result.status == "stopped_early"


def test_token_quota_stops_each_worker_after_its_first_extraction(brief):
    # 5 checks times 2 rounds = 10 workers; 6000 tokens gives each worker 600, one extraction
    deps = make_deps(budget=Budget(max_tokens=6000))
    result = asyncio.run(run_research(brief, deps))
    assert STOP_TOKEN_CAP in result.stop_reasons
    assert result.status == "stopped_early"


def test_a_single_round_budget_never_searches_twice(brief):
    deps = make_deps(budget=Budget(max_rounds=1))
    result = asyncio.run(run_research(brief, deps))
    assert len(deps.search.calls) == 5
