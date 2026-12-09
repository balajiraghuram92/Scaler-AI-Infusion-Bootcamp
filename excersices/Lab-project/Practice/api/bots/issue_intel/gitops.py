"""Thin, deterministic wrappers around the git CLI and pytest for the backport flow."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import subprocess
import sys
from typing import Literal

GIT_IDENTITY: dict[str, str] = {
    "GIT_AUTHOR_NAME": "Acme Backport Bot",
    "GIT_AUTHOR_EMAIL": "backport-bot@example.com",
    "GIT_COMMITTER_NAME": "Acme Backport Bot",
    "GIT_COMMITTER_EMAIL": "backport-bot@example.com",
}
TEST_TIMEOUT_SECONDS = 60


@dataclass(frozen=True)
class CherryPickResult:
    """Outcome of one `git cherry-pick -x` onto a fresh work branch."""

    status: Literal["clean", "conflict"]
    work_branch: str
    conflicted_files: tuple[str, ...] = ()


@dataclass(frozen=True)
class TestRun:
    """Result of running the repo's pytest suite."""

    passed: bool
    returncode: int
    output_tail: str


def run_git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run `git <args>` inside `repo` with a synthetic commit identity."""
    env = {**os.environ, **GIT_IDENTITY, "GIT_TERMINAL_PROMPT": "0"}
    return subprocess.run(
        ["git", *args], cwd=repo, env=env, capture_output=True, text=True, check=check
    )


def list_branches(repo: Path) -> list[str]:
    """Return all local branch names (short form, e.g. `release/2022.3`)."""
    out = run_git(repo, "for-each-ref", "--format=%(refname:short)", "refs/heads").stdout
    return [line for line in out.splitlines() if line]


def read_python_files(repo: Path, ref: str) -> dict[str, str]:
    """Return every tracked `.py` file at `ref` as {path: source}."""
    paths = run_git(repo, "ls-tree", "-r", "--name-only", ref).stdout.splitlines()
    return {
        path: run_git(repo, "show", f"{ref}:{path}").stdout
        for path in paths
        if path.endswith(".py")
    }


def work_branch_name(branch: str, ticket: str = "ACME-123") -> str:
    """Return `backport/<ticket>-<version>` for a target `release/<version>` branch."""
    return f"backport/{ticket}-{branch.removeprefix('release/')}"


def start_work_branch(repo: Path, branch: str, ticket: str = "ACME-123") -> str:
    """(Re)create the work branch at `branch`'s HEAD and check it out. Returns its name."""
    work = work_branch_name(branch, ticket)
    run_git(repo, "checkout", "-q", "-B", work, branch)
    return work


def cherry_pick(repo: Path, sha: str, branch: str, ticket: str = "ACME-123") -> CherryPickResult:
    """Create the work branch from `branch`, then cherry-pick `sha` with `-x`.

    Returns "clean" when the pick applies, or "conflict" with the conflicted paths. On conflict
    the tree is left mid-pick so the caller can abort or adapt it.
    """
    work = start_work_branch(repo, branch, ticket)
    pick = run_git(repo, "cherry-pick", "-x", sha, check=False)
    if pick.returncode == 0:
        return CherryPickResult(status="clean", work_branch=work)
    conflicted = tuple(
        run_git(repo, "diff", "--name-only", "--diff-filter=U").stdout.splitlines()
    )
    if not conflicted:
        raise RuntimeError(f"cherry-pick of {sha} failed without conflicts: {pick.stderr.strip()}")
    return CherryPickResult(status="conflict", work_branch=work, conflicted_files=conflicted)


def abort_cherry_pick(repo: Path) -> None:
    """Abort an in-progress cherry-pick and restore the work branch's HEAD."""
    run_git(repo, "cherry-pick", "--abort")


def commit_all(repo: Path, message: str) -> str:
    """Stage everything and commit without signing. Returns the new HEAD sha."""
    run_git(repo, "add", "-A")
    run_git(repo, "-c", "commit.gpgsign=false", "commit", "-q", "-m", message)
    return run_git(repo, "rev-parse", "HEAD").stdout.strip()


def branch_diff(repo: Path, base: str, head: str) -> str:
    """Return the unified diff from `base` to `head` (used as the PR record's diff)."""
    return run_git(repo, "diff", "--no-color", base, head).stdout


def show_patch(repo: Path, sha: str) -> str:
    """Return the patch introduced by `sha` (no commit header)."""
    return run_git(repo, "show", "--no-color", "--format=", sha).stdout


def run_tests(repo: Path, *paths: str) -> TestRun:
    """Run `python -m pytest -q [paths]` in `repo` with a 60 s timeout; return a short tail of output.

    With no paths the whole suite runs; with paths only those files or directories run.
    """
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *paths],
            cwd=repo,
            env=env,
            capture_output=True,
            text=True,
            timeout=TEST_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return TestRun(passed=False, returncode=-1, output_tail=f"timed out after {TEST_TIMEOUT_SECONDS}s")
    tail = "\n".join((proc.stdout + proc.stderr).splitlines()[-20:])
    return TestRun(passed=proc.returncode == 0, returncode=proc.returncode, output_tail=tail)
