"""Run-level budget: each limit stops the run cleanly, and the memo says so. The limits are plain Python, not model output.
Imports of app.run and the graph nodes are inside each test, so this file collects before every node exists."""
import threading
from dataclasses import replace

from app.budget import Budget
from app.schemas import SearchHit
from tests.fakes import StepClock, StubSearchTool, make_deps


class ManualClock:
    """Moves only when a test calls advance(), so the in-flight case does not depend on timing."""

    def __init__(self) -> None:
        self._now = 0.0
        self._lock = threading.Lock()

    def __call__(self) -> float:
        with self._lock:
            return self._now

    def advance(self, seconds: float) -> None:
        with self._lock:
            self._now += seconds


class SlowSearch(StubSearchTool):
    """A provider call that takes `took_s` on the test clock, and still returns its hits."""

    def __init__(self, hits: list[SearchHit], clock: ManualClock, took_s: float) -> None:
        super().__init__(hits)
        self._clock = clock
        self._took_s = took_s

    def search(self, query: str, max_results: int) -> list[SearchHit]:
        hits = super().search(query, max_results)
        self._clock.advance(self._took_s)
        return hits


def test_search_cap_drops_extra_sub_questions(search_hits, scripted, question):
    from app.run import run_research

    subs = scripted["plan_three"]["sub_questions"]
    budget = Budget(max_searches=2, max_pages=30, timeout_s=60.0)
    deps, search = make_deps([scripted["plan_three"], scripted["memo"]], search_hits, budget=budget)

    result = run_research(question, deps)

    assert sorted(search.calls) == sorted(subs[:2])
    assert any("search budget" in note for note in result.budget_notes)
    assert "stopped early" in result.memo


def test_wall_clock_limit_stops_before_any_search(search_hits, scripted, question):
    from app.run import run_research

    budget = Budget(max_searches=5, max_pages=30, timeout_s=60.0)
    deps, search = make_deps(
        [scripted["plan_two"]],
        search_hits,
        budget=budget,
        clock=StepClock(step=40.0),  # planning reads 40 s in; every worker reads 80 s or later
    )

    result = run_research(question, deps)

    assert search.calls == []
    assert any("wall-clock" in note for note in result.budget_notes)
    assert result.status == "stopped: timeout"
    assert "**Status:** stopped: timeout" in result.memo
    assert "wall-clock" in result.memo


def test_in_flight_search_past_the_limit_reports_stopped_timeout(search_hits, scripted, question):
    from app.run import run_research

    clock = ManualClock()
    budget = Budget(max_searches=5, max_pages=30, timeout_s=60.0)
    deps, _ = make_deps([scripted["plan_two"]], search_hits, budget=budget, clock=clock)
    slow = SlowSearch(search_hits, clock, took_s=100.0)  # each provider call outlasts the whole limit
    deps = replace(deps, search=slow)

    result = run_research(question, deps)

    assert slow.calls  # at least one call started before the limit
    assert len(result.sources) == 3  # and its hits were kept
    assert result.status == "stopped: timeout"
    assert "**Status:** stopped: timeout" in result.memo
    assert "wall-clock" in result.memo


def test_page_quota_trims_each_worker_result(search_hits):
    from app.graph.workers import make_worker_node

    deps, _ = make_deps([], search_hits)
    worker = make_worker_node(deps)

    out = worker({"sub_question": "any question", "quota": 2, "started_at": 0.0})

    assert len(out["hits"]) == 2
    assert out["searched"] == ["any question"]
