"""Phase 4 run_command: the allow-list, no shell, secret names hidden from output, and pytest only with approval.

Imports app.tools.commands, which exists from Phase 4.
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import pytest

from app.config import DEFAULT_LIMITS
from app.errors import GuardError
from app.guards import Workspace
from app.state import RunLog, ToolContext
from app.tools import runner
from app.tools.commands import run_command
from helpers import Approvals


def _ctx(workspace: Path, approve: Approvals | None = None) -> ToolContext:
    return ToolContext(ws=Workspace(workspace), log=RunLog(), limits=DEFAULT_LIMITS, approve=approve or Approvals())


@pytest.mark.parametrize(
    "command",
    ["ls", "pwd", "cat bill_splitter.py", "wc -l bill_splitter.py", "head -n 3 bill_splitter.py", "tail -n 2 test_bill_splitter.py"],
)
def test_read_only_commands_run_without_approval(workspace: Path, command: str) -> None:
    ctx = _ctx(workspace)
    result = run_command(ctx, command)
    assert result.startswith("exit code 0")
    assert ctx.approve.asked == []  # free commands never ask


def test_ls_lists_the_fixture(workspace: Path) -> None:
    assert "bill_splitter.py" in run_command(_ctx(workspace), "ls")


@pytest.mark.parametrize(
    "command",
    ["ls && rm -rf .", "ls; rm bill_splitter.py", "cat bill_splitter.py | wc", "echo hi > bill_splitter.py", "echo $HOME", "ls `pwd`"],
)
def test_chaining_pipes_redirects_and_substitution_are_refused(workspace: Path, command: str) -> None:
    before = (workspace / "bill_splitter.py").read_text(encoding="utf-8")
    with pytest.raises(GuardError, match="not allowed"):
        run_command(_ctx(workspace), command)
    assert (workspace / "bill_splitter.py").read_text(encoding="utf-8") == before


@pytest.mark.parametrize("command", ["curl https://example.invalid", "rm bill_splitter.py", "python -c 'print(1)'", "sh -c ls"])
def test_programs_outside_the_allow_list_are_refused(workspace: Path, command: str) -> None:
    with pytest.raises(GuardError, match="is not allowed"):
        run_command(_ctx(workspace), command)


def test_find_exec_and_delete_are_refused(workspace: Path) -> None:
    with pytest.raises(GuardError, match="find may only search"):
        run_command(_ctx(workspace), "find . -name bill_splitter.py -delete")
    with pytest.raises(GuardError, match="find may only search"):
        run_command(_ctx(workspace), "find . -name bill_splitter.py -exec cat {} +")


@pytest.mark.parametrize("command", ["cat ~/.ssh/id_rsa", "cat .aws/credentials", "cat .env", "cat ../outside.txt"])
def test_secret_and_escaping_paths_are_refused(workspace: Path, command: str) -> None:
    with pytest.raises(GuardError):
        run_command(_ctx(workspace), command)


@pytest.mark.skipif(shutil.which("grep") is None, reason="needs grep on PATH")
def test_recursive_grep_and_ls_hide_secret_files(workspace: Path) -> None:
    (workspace / ".env").write_text("needle=1\n", encoding="utf-8")
    (workspace / ".aws").mkdir()
    (workspace / ".aws" / "credentials").write_text("needle=2\n", encoding="utf-8")
    (workspace / "notes.txt").write_text("needle in an ordinary file\n", encoding="utf-8")
    grep_out = run_command(_ctx(workspace), "grep -rn needle .")
    assert "notes.txt" in grep_out
    assert ".env" not in grep_out
    assert ".aws" not in grep_out
    ls_out = run_command(_ctx(workspace), "ls -a")
    assert ".env" not in ls_out.splitlines()
    assert ".aws" not in ls_out.splitlines()


def test_pytest_asks_first_and_a_no_never_starts_it(workspace: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def must_not_run(*_args: Any, **_kwargs: Any) -> None:
        raise AssertionError("pytest started without approval")

    monkeypatch.setattr(runner.subprocess, "Popen", must_not_run)  # the runner starts processes with Popen since 27 Nov
    approvals = Approvals(answer=False)
    result = run_command(_ctx(workspace, approvals), "pytest -q")
    assert "REJECTED" in result
    assert approvals.asked == ["run `pytest -q`"]


@pytest.mark.parametrize("command", ["pytest -p evil", "pytest --rootdir=/", "pytest ../other_tests.py"])
def test_pytest_flags_and_paths_outside_the_list_are_refused(workspace: Path, command: str) -> None:
    approvals = Approvals()
    with pytest.raises(GuardError):
        run_command(_ctx(workspace, approvals), command)
    assert approvals.asked == []  # refused before anyone is asked
