"""Phase 2 file tools: listing, find_files, read-before-write, approved diffs and the atomic replace.

Imports app.state and app.tools.files, which exist from Phase 2.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from app.config import DEFAULT_LIMITS
from app.errors import GuardError
from app.guards import Workspace
from app.state import RunLog, ToolContext
from app.tools.files import find_files, list_files, read_file, write_file
from helpers import Approvals


def _ctx(workspace: Path, approve: Approvals | None = None) -> ToolContext:
    return ToolContext(ws=Workspace(workspace), log=RunLog(), limits=DEFAULT_LIMITS, approve=approve or Approvals())


def test_listing_hides_env_git_ssh_and_aws(workspace: Path) -> None:
    (workspace / ".env").write_text("SAMPLE_VALUE=1\n", encoding="utf-8")
    (workspace / ".git").mkdir()
    (workspace / ".git" / "config").write_text("[core]\n", encoding="utf-8")
    (workspace / ".ssh").mkdir()
    (workspace / ".ssh" / "id_rsa").write_text("not a real key\n", encoding="utf-8")
    (workspace / ".aws").mkdir()
    (workspace / ".aws" / "credentials").write_text("not a real key\n", encoding="utf-8")
    listing = list_files(Workspace(workspace))
    assert "bill_splitter.py" in listing
    for hidden in (".env", ".git", ".ssh", ".aws", "id_rsa", "credentials"):
        assert hidden not in listing


def test_symlinked_folder_is_not_walked(workspace: Path, tmp_path: Path) -> None:
    outside_dir = tmp_path / "outside_folder"
    outside_dir.mkdir()
    (outside_dir / "leak.txt").write_text("outside\n", encoding="utf-8")
    try:
        os.symlink(outside_dir, workspace / "linked", target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("this system cannot create symlinks")
    assert "leak.txt" not in list_files(Workspace(workspace))


def test_find_files_matches_by_glob(workspace: Path) -> None:
    found = find_files(Workspace(workspace), "*.py").splitlines()
    assert found == ["bill_splitter.py", "test_bill_splitter.py"]


@pytest.mark.parametrize("pattern", ["../*", "/etc/*", "**/../../*"])
def test_find_files_refuses_patterns_that_leave_the_root(workspace: Path, pattern: str) -> None:
    with pytest.raises(GuardError):
        find_files(Workspace(workspace), pattern)


def test_find_files_does_not_list_secret_names(workspace: Path) -> None:
    (workspace / ".env").write_text("SAMPLE_VALUE=1\n", encoding="utf-8")
    assert ".env" not in find_files(Workspace(workspace), "*").splitlines()


def test_write_without_a_prior_read_is_refused(workspace: Path) -> None:
    ctx = _ctx(workspace)
    with pytest.raises(GuardError, match="read_file"):
        write_file(ctx, "bill_splitter.py", "x = 1\n")
    assert ctx.approve.asked == []  # refused before anyone is asked


def test_rejected_write_changes_nothing(workspace: Path) -> None:
    approvals = Approvals(answer=False)
    ctx = _ctx(workspace, approvals)
    original = (workspace / "bill_splitter.py").read_text(encoding="utf-8")
    read_file(ctx, "bill_splitter.py")
    result = write_file(ctx, "bill_splitter.py", original.replace("tip_percent\n", "tip_percent / 100\n"))
    assert "REJECTED" in result
    assert (workspace / "bill_splitter.py").read_text(encoding="utf-8") == original
    assert ctx.log.writes == 0
    assert ctx.log.diffs == []
    assert approvals.asked[0].startswith("write bill_splitter.py\n")  # the diff was shown to the human


def test_approved_write_records_the_diff_and_marks_tests_stale(workspace: Path) -> None:
    ctx = _ctx(workspace)
    read_file(ctx, "bill_splitter.py")
    original = (workspace / "bill_splitter.py").read_text(encoding="utf-8")
    write_file(ctx, "bill_splitter.py", original.replace("tip_percent\n", "tip_percent / 100\n"))
    assert ctx.log.writes == 1
    assert "-    tip = total * tip_percent\n" in ctx.log.diffs[0]
    assert ctx.log.tests_stale is True


def test_planted_temp_name_link_cannot_redirect_a_write(workspace: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside_target.txt"
    outside.write_text("untouched\n", encoding="utf-8")
    try:
        os.symlink(outside, workspace / "bill_splitter.py.mini-cursor.tmp")
    except (OSError, NotImplementedError):
        pytest.skip("this system cannot create symlinks")
    ctx = _ctx(workspace)
    read_file(ctx, "bill_splitter.py")  # a complete read, so the write is allowed
    write_file(ctx, "bill_splitter.py", "def split_bill():\n    return 0\n")
    assert outside.read_text(encoding="utf-8") == "untouched\n"  # the link was not followed
    assert "return 0" in (workspace / "bill_splitter.py").read_text(encoding="utf-8")
