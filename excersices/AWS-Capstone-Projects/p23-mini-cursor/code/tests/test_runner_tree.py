"""27 Nov fix pass: a timeout kills the whole process tree, and the sandbox wrapper is opt-in. Offline.

The hang test starts a real grandchild that keeps the output pipe open. Before the fix, the run
never returned (on Windows the grandchild kept the pipe open after the direct child was killed).
The test runs in a thread so a regression fails in about 40 seconds instead of hanging the suite.
"""

from __future__ import annotations

import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

import pytest

from app.config import DEFAULT_LIMITS, Limits
from app.guards import Workspace
from app.state import RunLog, ToolContext
from app.tools import runner
from app.tools.runner import SANDBOX_ENV, run_tests, sandbox_prefix
from helpers import Approvals

GRANDCHILD_HANG = (
    "import subprocess, sys, time\n\n\n"
    "def test_spawns_a_grandchild_and_hangs():\n"
    "    subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\n"
    "    time.sleep(120)\n"
)


def _ctx(root: Path, limits: Limits = DEFAULT_LIMITS) -> ToolContext:
    return ToolContext(ws=Workspace(root), log=RunLog(), limits=limits, approve=Approvals())


def test_timeout_kills_the_grandchild_and_the_run_returns(workspace: Path) -> None:
    (workspace / "test_bill_splitter.py").unlink()
    (workspace / "test_hang.py").write_text(GRANDCHILD_HANG, encoding="utf-8")
    ctx = _ctx(workspace, Limits(test_timeout_s=3))
    done: dict[str, Any] = {}

    def worker() -> None:
        run_tests(ctx)
        done["ok"] = True

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    thread.join(timeout=40)
    assert done.get("ok") is True, "the run did not return after the timeout (grandchild still holds the pipe)"
    run = ctx.log.test_runs[-1]
    assert run.status == "error"
    assert "timed out" in run.output


def test_sandbox_is_unset_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(SANDBOX_ENV, raising=False)
    assert sandbox_prefix() == []


def test_sandbox_words_are_put_in_front_of_the_argv_and_never_run_through_a_shell(
    workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(SANDBOX_ENV, "wrapper-tool --flag value")
    seen: dict[str, Any] = {}

    class FakePopen:
        def __init__(self, argv: list[str], **kwargs: Any) -> None:
            seen["argv"] = argv
            seen.update(kwargs)
            self.pid = 0
            self.returncode = 0

        def communicate(self, timeout: float | None = None) -> tuple[str, str]:
            return "", ""

    monkeypatch.setattr(runner.subprocess, "Popen", FakePopen)
    run_tests(_ctx(workspace))
    assert seen["argv"][:3] == ["wrapper-tool", "--flag", "value"]
    assert seen["argv"][3] == sys.executable
    assert seen["shell"] is False


def test_a_broken_sandbox_value_is_reported_as_an_error_not_raised(
    workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(SANDBOX_ENV, 'unbalanced "quote')
    ctx = _ctx(workspace)
    run_tests(ctx)
    run = ctx.log.test_runs[-1]
    assert run.status == "error"
    assert SANDBOX_ENV in run.output


def test_the_process_is_started_in_its_own_group_on_this_platform() -> None:
    kwargs = runner._own_group_kwargs()
    if sys.platform == "win32":
        assert kwargs == {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    else:
        assert kwargs == {"start_new_session": True}
