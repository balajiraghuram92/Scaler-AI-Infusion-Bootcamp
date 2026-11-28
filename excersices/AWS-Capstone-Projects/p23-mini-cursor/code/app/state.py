"""Run records and the tool context. Everything here lives in memory for one question and is never persisted."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Literal

from app.config import Limits
from app.guards import Workspace

TestStatus = Literal["passed", "failed", "error", "stale", "not_run"]
Approver = Callable[[str], bool]  # asks the human; True only on an explicit yes
Searcher = Callable[[str], str]  # query in, formatted results out; injected so tests pass a fake


def deny_all(_request: str) -> bool:
    """The default approver: nothing is approved unless the caller passes a real one."""
    return False


@dataclass
class TestRun:
    status: Literal["passed", "failed", "error"]
    exit_code: int | None
    output: str


@dataclass
class RunLog:
    diffs: list[str] = field(default_factory=list)
    refusals: list[str] = field(default_factory=list)
    test_runs: list[TestRun] = field(default_factory=list)
    read_paths: set[str] = field(default_factory=set)
    writes: int = 0
    tests_stale: bool = False  # True after an approved write, until pytest runs again

    def test_status(self) -> TestStatus:
        if not self.test_runs:
            return "not_run"
        if self.tests_stale:
            return "stale"
        return self.test_runs[-1].status


@dataclass
class ToolContext:
    ws: Workspace
    log: RunLog
    limits: Limits
    approve: Approver = deny_all  # every write and every pytest run asks through this
    search: Searcher | None = None  # None: web_search builds the Tavily search from TAVILY_API_KEY when used
