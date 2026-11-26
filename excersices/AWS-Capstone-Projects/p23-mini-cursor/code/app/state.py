"""Run records. Everything here lives in memory for one run and is never persisted."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from app.config import Limits
from app.guards import Workspace

TestStatus = Literal["passed", "failed", "error", "stale", "not_run"]
StopReason = Literal["finished", "step_limit", "model_error"]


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
    tests_stale: bool = False  # True after a write, until run_tests runs again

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


@dataclass(frozen=True)
class RunOutcome:
    stop_reason: StopReason
    tests_status: TestStatus
    claim_mismatch: bool
    steps: int
    report: str
    log: RunLog
