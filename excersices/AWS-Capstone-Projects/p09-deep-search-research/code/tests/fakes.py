"""Test doubles with the same method names as the real parts, so the production code path runs unchanged."""
import json
import threading
from datetime import date

from langchain_core.language_models.fake_chat_models import FakeListChatModel

from app.budget import Budget
from app.schemas import SearchHit

AS_OF = date(2026, 11, 20)


class StubSearchTool:
    """Returns the same canned hits for every query and ignores max_results, so the worker must trim.

    Records every query it receives. Queries in fail_on raise, to simulate a provider outage.
    """

    def __init__(self, hits: list[SearchHit], fail_on: frozenset[str] = frozenset()) -> None:
        self._hits = list(hits)
        self._fail_on = fail_on
        self._lock = threading.Lock()
        self.calls: list[str] = []

    def search(self, query: str, max_results: int) -> list[SearchHit]:
        with self._lock:
            self.calls.append(query)
        if query in self._fail_on:
            raise RuntimeError("simulated provider outage")
        return list(self._hits)


class StepClock:
    """Each read moves time forward by `step`. Pushes a run past its deadline without sleeping."""

    def __init__(self, step: float) -> None:
        self._now = 0.0
        self._step = step
        self._lock = threading.Lock()

    def __call__(self) -> float:
        with self._lock:
            now = self._now
            self._now += self._step
            return now


def make_reply(value: dict | str) -> str:
    """Scripted model reply: a dict becomes JSON text, a string is returned unchanged."""
    return json.dumps(value) if isinstance(value, dict) else value


def make_deps(
    replies: list,
    hits: list[SearchHit],
    *,
    budget: Budget | None = None,
    clock=None,
    fail_on: frozenset[str] = frozenset(),
) -> tuple["Deps", StubSearchTool]:
    from app.graph.deps import Deps  # imported here: planner tests can use make_reply before Phase 2 exists

    search = StubSearchTool(hits, fail_on)
    deps = Deps(
        llm=FakeListChatModel(responses=[make_reply(r) for r in replies]),
        search=search,
        as_of=AS_OF,
        budget=budget or Budget(max_searches=5, max_pages=30, timeout_s=60.0),
        clock=clock or (lambda: 0.0),
    )
    return deps, search
