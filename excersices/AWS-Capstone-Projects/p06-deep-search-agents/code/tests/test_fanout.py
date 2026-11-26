"""Fan-out: one Send per check, one search call per check, a page quota per worker, and a failed search that does not fail the run."""
import asyncio

from langgraph.types import Send

from app.graph.plan import make_fanout
from app.run import run_research
from app.schemas import CheckSpec
from tests.fakes import make_deps

PLANNED_QUERIES = [
    "Does Cobalt Remit Ltd hold a current payment licence?",
    "Did Cobalt Remit Ltd report any payment incidents in 2026?",
    "What is the current per-transaction fee charged by Cobalt Remit Ltd?",
    "Who is the chief executive of Cobalt Remit Ltd?",
]


def _checks() -> list[CheckSpec]:
    return [
        CheckSpec(id=f"c{i}", key=f"check_key_{i}", description=query, asserted_value="x")
        for i, query in enumerate(PLANNED_QUERIES, start=1)
    ]


def test_fanout_sends_one_worker_per_check(deps):
    sends = make_fanout(deps)({"checks": _checks(), "started_at": 0.0})
    assert all(isinstance(send, Send) for send in sends)
    assert [send.node for send in sends] == ["check_worker"] * 4
    assert sorted(send.arg["check"].id for send in sends) == ["c1", "c2", "c3", "c4"]


def test_fanout_splits_the_page_quota_so_the_total_cannot_exceed_max_pages(deps):
    sends = make_fanout(deps)({"checks": _checks(), "started_at": 0.0})
    quotas = {send.arg["quota"] for send in sends}
    assert quotas == {deps.budget.max_pages // 4}
    assert sum(quotas) * 4 <= deps.budget.max_pages


def test_fanout_goes_straight_to_report_when_planning_failed(deps):
    assert make_fanout(deps)({"plan_error": "planner reply is not a valid plan"}) == "report"


def test_one_search_per_check_on_the_fixture(brief):
    deps = make_deps()
    asyncio.run(run_research(brief, deps))
    assert sorted(deps.search.calls) == sorted(PLANNED_QUERIES)
    assert deps.gate.calls.count("search") == 4


def test_failed_search_is_recorded_and_the_other_checks_still_verdict(brief):
    deps = make_deps(search_fail_on=frozenset({PLANNED_QUERIES[3]}))
    result = asyncio.run(run_research(brief, deps))
    assert result.status == "complete"
    assert "error: c4 search: RuntimeError" in result.budget_notes
    verdicts = {v.check_id: v.verdict for v in result.verdicts}
    assert verdicts["c1"] == "verified"
    assert verdicts["c4"] == "unknown"
