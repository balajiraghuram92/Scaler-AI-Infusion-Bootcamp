"""Synthetic repo shape and the git/pytest wrappers (real git, real subprocess, offline)."""

from bots.issue_intel.gitops import (
    abort_cherry_pick,
    cherry_pick,
    commit_all,
    list_branches,
    run_git,
    run_tests,
    show_patch,
)
from bots.issue_intel.repo_fixture import FIX_MESSAGE, AcmeRepo


def _head(repo, ref: str = "HEAD") -> str:
    return run_git(repo.path, "rev-parse", ref).stdout.strip()


def test_fixture_has_three_branches_and_fix_commit(acme_repo: AcmeRepo):
    branches = list_branches(acme_repo.path)
    assert {"main", "release/2022.3", "release/2021.3"} <= set(branches)
    assert run_git(acme_repo.path, "log", "-1", "--format=%s", acme_repo.fix_sha).stdout.strip() == FIX_MESSAGE
    assert _head(acme_repo, "main") == acme_repo.fix_sha


def test_2022_3_keeps_buggy_pre_fix_layout_and_2021_3_is_legacy(acme_repo: AcmeRepo):
    pre_fix = run_git(acme_repo.path, "show", f"{acme_repo.fix_sha}^:acme_engine/billing.py").stdout
    on_2022 = run_git(acme_repo.path, "show", "release/2022.3:acme_engine/billing.py").stdout
    assert on_2022 == pre_fix and "round(amount" in pre_fix

    missing = run_git(acme_repo.path, "cat-file", "-e", "release/2021.3:acme_engine/billing.py", check=False)
    assert missing.returncode != 0
    legacy = run_git(acme_repo.path, "show", "release/2021.3:acme_engine/legacy/billing_legacy.py").stdout
    assert "def calc_invoice_total(" in legacy


def test_cherry_pick_applies_cleanly_on_2022_3(acme_repo: AcmeRepo):
    picked = cherry_pick(acme_repo.path, acme_repo.fix_sha, "release/2022.3")
    assert picked.status == "clean"
    assert picked.work_branch == "backport/ACME-123-2022.3"
    assert _head(acme_repo) == _head(acme_repo, picked.work_branch)
    assert "subtotal = sum(lines)" in (acme_repo.path / "acme_engine/billing.py").read_text()


def test_cherry_pick_conflicts_on_2021_3_and_abort_restores_tree(acme_repo: AcmeRepo):
    picked = cherry_pick(acme_repo.path, acme_repo.fix_sha, "release/2021.3")
    assert picked.status == "conflict"
    assert "acme_engine/billing.py" in picked.conflicted_files
    abort_cherry_pick(acme_repo.path)
    assert run_git(acme_repo.path, "status", "--porcelain").stdout.strip() == ""


def test_run_tests_reports_pass_then_fail(acme_repo: AcmeRepo):
    cherry_pick(acme_repo.path, acme_repo.fix_sha, "release/2022.3")
    assert run_tests(acme_repo.path).passed is True

    (acme_repo.path / "tests" / "test_zz_fail.py").write_text("def test_no():\n    assert False\n")
    failed = run_tests(acme_repo.path)
    assert failed.passed is False and failed.returncode != 0


def test_show_patch_and_commit_all(acme_repo: AcmeRepo):
    assert "+    subtotal = sum(lines)" in show_patch(acme_repo.path, acme_repo.fix_sha)

    (acme_repo.path / "NOTES.txt").write_text("synthetic note\n")
    sha = commit_all(acme_repo.path, "ACME-123: add note")
    assert sha == _head(acme_repo)
    assert run_git(acme_repo.path, "log", "-1", "--format=%s").stdout.strip() == "ACME-123: add note"
