"""pytest runner: approval first, a fixed argv, no API key in the test process, and a hang is an error, never a pass."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

from app.config import DEFAULT_LIMITS, PYTEST_ARGV, Limits
from app.guards import Workspace
from app.state import RunLog, ToolContext
from app.tools import runner
from app.tools.runner import KEEP_ENV, run_tests
from helpers import Approvals


def _ctx(root: Path, limits: Limits = DEFAULT_LIMITS) -> ToolContext:
    return ToolContext(ws=Workspace(root), log=RunLog(), limits=limits, approve=Approvals())


def test_pytest_is_started_with_a_fixed_argv_no_shell_and_a_cleared_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: dict[str, Any] = {}

    class FakePopen:
        """Records the Popen call and reports a clean pass. No real pytest run; the call is what we check."""

        def __init__(self, argv: list[str], **kwargs: Any) -> None:
            seen["argv"] = argv
            seen.update(kwargs)
            self.pid = 0
            self.returncode = 0

        def communicate(self, timeout: float | None = None) -> tuple[str, str]:
            return "", ""

    monkeypatch.setattr(runner.subprocess, "Popen", FakePopen)
    monkeypatch.setenv("MINI_CURSOR_LLM_API_KEY", "not-a-real-key")
    monkeypatch.setenv("SAMPLE_UNLISTED_VAR", "1")
    ctx = _ctx(tmp_path)
    assert "tests passed" in run_tests(ctx)
    assert seen["argv"] == [sys.executable, *PYTEST_ARGV]  # fixed list; no model text in it
    assert seen["shell"] is False
    assert seen["cwd"] == ctx.ws.root
    env = seen["env"]
    assert set(env) <= set(KEEP_ENV) | {"PYTHONDONTWRITEBYTECODE"}  # allowlist only
    assert "MINI_CURSOR_LLM_API_KEY" not in env
    assert "SAMPLE_UNLISTED_VAR" not in env


def test_test_process_does_not_inherit_api_keys(workspace: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MINI_CURSOR_LLM_API_KEY", "not-a-real-key")
    (workspace / "test_bill_splitter.py").unlink()  # keep the run to one passing check
    (workspace / "test_env.py").write_text(
        "import os\n\n\ndef test_no_api_key_in_env():\n"
        "    assert 'MINI_CURSOR_LLM_API_KEY' not in os.environ\n",
        encoding="utf-8",
    )
    ctx = _ctx(workspace)
    run_tests(ctx)
    assert ctx.log.test_runs[-1].status == "passed"


def test_timeout_is_reported_as_error_not_pass(workspace: Path) -> None:
    (workspace / "test_bill_splitter.py").unlink()
    (workspace / "test_slow.py").write_text(
        "import time\n\n\ndef test_slow():\n    time.sleep(30)\n",
        encoding="utf-8",
    )
    ctx = _ctx(workspace, Limits(test_timeout_s=2))
    run_tests(ctx)
    run = ctx.log.test_runs[-1]
    assert run.status == "error"
    assert "timed out" in run.output


def test_run_is_recorded_only_after_approval(workspace: Path) -> None:
    approvals = Approvals(answer=False)
    ctx = ToolContext(ws=Workspace(workspace), log=RunLog(), limits=DEFAULT_LIMITS, approve=approvals)
    assert "REJECTED" in run_tests(ctx, ("-q",))
    assert ctx.log.test_runs == []  # nothing ran, so nothing can count as a pass
    assert approvals.asked == ["run `pytest -q`"]
