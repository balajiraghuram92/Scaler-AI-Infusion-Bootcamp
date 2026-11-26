"""Budget: the wall-clock limit, the search cap and the page cap are plain Python. A stopped run says so in its status and report."""
import asyncio

import pytest

from app.budget import STOP_PAGE_CAP, STOP_SEARCH_CAP, STOP_WALL_CLOCK, Budget, expired, page_quota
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
    assert "planner proposed 4 checks; kept the first 2" in result.budget_notes
    assert result.status == "stopped_early"


def test_page_cap_trims_the_fetches_and_says_so(brief):
    deps = make_deps(budget=Budget(max_pages=8))
    result = asyncio.run(run_research(brief, deps))
    assert len(deps.fetch.calls) <= 8
    assert STOP_PAGE_CAP in result.stop_reasons
    assert any(note.startswith("page cap:") for note in result.budget_notes)
    assert result.status == "stopped_early"


@pytest.mark.parametrize("kwargs", [{"max_searches": 0}, {"max_searches": 6}, {"max_pages": 0}, {"timeout_s": 0.0}])
def test_zero_or_oversized_limits_are_rejected(kwargs):
    with pytest.raises(ValueError):
        Budget(**kwargs)


def test_page_quota_never_exceeds_the_total():
    for workers in range(1, 6):
        assert page_quota(12, workers) * workers <= 12


def test_expired_compares_two_readings_from_the_same_clock():
    assert expired(started_at=10.0, now=70.0, timeout_s=60.0)
    assert not expired(started_at=10.0, now=69.9, timeout_s=60.0)
