"""End-to-end backport on the synthetic repo with deterministic test adapters, plus the LangGraph interrupt."""

from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from bots.issue_intel.ast_map import Match, list_functions
from bots.issue_intel.backport import (
    REGRESSION_PATH,
    added_test_source,
    backport_fix,
    failed_on_assertion,
    locate_fixed_function,
    port_regression_test,
)
from bots.issue_intel.gitops import TestRun as _TestRun, commit_all, run_git
from bots.issue_intel.graph import build_backport_graph
from bots.issue_intel.repo_fixture import AcmeRepo

FIXED_FUNCTION = '''def compute_invoice_total(lines: list[float], tax_rate: float) -> float:
    """Return the invoice total including tax, rounded once on the total."""
    subtotal = sum(lines)
    return round(subtotal * (1 + tax_rate), 2)
'''

LEGACY_MATCH = Match(
    path="acme_engine/legacy/billing_legacy.py",
    name="calc_invoice_total",
    lineno=4,
    score=1.0,
    reason="exact name",
)


class RecordingRenameAdapter:
    """Deterministic stand-in for the LLM: swaps the counterpart's body for the fixed body, renamed."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, str]] = []

    def __call__(self, original_patch: str, match: Match, target_source: str) -> str | None:
        self.calls.append((original_patch, match.path, match.name))
        info = list_functions(target_source)[match.name]
        fixed = FIXED_FUNCTION.replace("def compute_invoice_total", f"def {match.name}").splitlines()
        lines = target_source.splitlines()
        return "\n".join(lines[: info.lineno - 1] + fixed + lines[info.end_lineno :]) + "\n"


def _never_called(original_patch: str, match: Match, target_source: str) -> str | None:
    raise AssertionError("adapter must not run when the cherry-pick is clean")


def _declining(original_patch: str, match: Match, target_source: str) -> str | None:
    return None


def _broken(original_patch: str, match: Match, target_source: str) -> str | None:
    return "def calc_invoice_total(:\n"


def _unchanged(original_patch: str, match: Match, target_source: str) -> str | None:
    return target_source


def _renamed_but_still_buggy(original_patch: str, match: Match, target_source: str) -> str | None:
    # Touches the file but keeps per-line rounding: the existing suite passes, the regression must not.
    return target_source + "# adapter touched this file but kept the bug\n"


def _file_on(repo: AcmeRepo, branch: str, path: str) -> str:
    return run_git(repo.path, "show", f"{branch}:{path}").stdout


def test_locate_fixed_function_points_at_trunk_billing_function(acme_repo: AcmeRepo):
    target = locate_fixed_function(acme_repo.path, acme_repo.fix_sha)
    assert (target.path, target.name) == ("acme_engine/billing.py", "compute_invoice_total")
    assert "round(amount" in target.source


def test_added_test_source_is_only_the_fix_regression_test(acme_repo: AcmeRepo):
    source, extra_imports = added_test_source(acme_repo.path, acme_repo.fix_sha)
    assert "def test_rounds_once_on_total" in source
    assert "def test_single_line_with_tax" not in source
    assert extra_imports == []


def test_port_regression_test_rewrites_import_and_name(acme_repo: AcmeRepo):
    source, extra_imports = added_test_source(acme_repo.path, acme_repo.fix_sha)
    ported = port_regression_test(source, LEGACY_MATCH, extra_imports=extra_imports)
    assert ported.startswith("from acme_engine.legacy.billing_legacy import calc_invoice_total\n")
    assert "calc_invoice_total([0.125, 0.125, 0.125], 0.0) == 0.38" in ported
    assert "compute_invoice_total" not in ported


def test_backport_clean_on_2022_3_never_calls_adapter(acme_repo: AcmeRepo):
    [result] = backport_fix(acme_repo.path, acme_repo.fix_sha, ["release/2022.3"], _never_called)
    assert result.outcome == "clean"
    assert result.tests_passed is True
    assert result.bug_reproduced is True and result.regression_passes is True
    assert result.counterpart_path == "acme_engine/billing.py"
    assert result.work_branch == "backport/ACME-123-2022.3"
    assert "subtotal = sum(lines)" in result.diff


def test_backport_adapted_on_2021_3_renames_counterpart(acme_repo: AcmeRepo):
    adapter = RecordingRenameAdapter()
    [result] = backport_fix(acme_repo.path, acme_repo.fix_sha, ["release/2021.3"], adapter)

    assert result.outcome == "adapted"
    assert result.tests_passed is True
    assert result.bug_reproduced is True and result.regression_passes is True
    assert result.counterpart_path == "acme_engine/legacy/billing_legacy.py"
    [(patch, path, name)] = adapter.calls
    assert "compute_invoice_total" in patch
    assert (path, name) == ("acme_engine/legacy/billing_legacy.py", "calc_invoice_total")

    adapted = _file_on(acme_repo, result.work_branch, "acme_engine/legacy/billing_legacy.py")
    assert "def calc_invoice_total(" in adapted and "subtotal = sum(lines)" in adapted
    assert "test_acme123_regression" in _file_on_tree(acme_repo, result.work_branch)


def _file_on_tree(repo: AcmeRepo, branch: str) -> str:
    return run_git(repo.path, "ls-tree", "-r", "--name-only", branch).stdout


def test_backport_needs_human_when_adapter_returns_none(acme_repo: AcmeRepo):
    [result] = backport_fix(acme_repo.path, acme_repo.fix_sha, ["release/2021.3"], _declining)
    assert result.outcome == "needs_human"
    assert "adapter declined" in result.reason
    assert result.tests_passed is None
    assert result.regression_passes is False


def test_backport_needs_human_when_adapter_returns_file_unchanged(acme_repo: AcmeRepo):
    [result] = backport_fix(acme_repo.path, acme_repo.fix_sha, ["release/2021.3"], _unchanged)
    assert result.outcome == "needs_human"
    assert "unchanged" in result.reason


def test_backport_needs_human_when_adapted_code_is_broken(acme_repo: AcmeRepo):
    [result] = backport_fix(acme_repo.path, acme_repo.fix_sha, ["release/2021.3"], _broken)
    assert result.outcome == "needs_human"
    assert result.reason.startswith("regression still failing")
    assert result.regression_passes is False
    assert result.tests_passed is False


def test_backport_needs_human_when_adapter_does_not_fix_the_bug(acme_repo: AcmeRepo):
    # The existing legacy suite still passes, so only the ported ACME-123 regression can catch this.
    [result] = backport_fix(acme_repo.path, acme_repo.fix_sha, ["release/2021.3"], _renamed_but_still_buggy)
    assert result.outcome == "needs_human"
    assert result.reason.startswith("regression still failing")
    assert result.bug_reproduced is True
    assert result.regression_passes is False
    # The committed regression test is part of the full suite, so the suite is red too.
    assert result.tests_passed is False


def test_backport_needs_human_when_fix_does_not_reproduce(acme_repo: AcmeRepo):
    # A branch that already contains the fix: the ported regression passes before anything is applied.
    run_git(acme_repo.path, "checkout", "-q", "-b", "release/2023.1", acme_repo.trunk)
    run_git(acme_repo.path, "checkout", "-q", acme_repo.trunk)

    adapter = RecordingRenameAdapter()
    [result] = backport_fix(acme_repo.path, acme_repo.fix_sha, ["release/2023.1"], adapter)
    assert result.outcome == "needs_human"
    assert result.reason.startswith("fix did not reproduce on release/2023.1")
    assert result.bug_reproduced is False
    assert adapter.calls == []


def test_backport_needs_human_without_counterpart(acme_repo: AcmeRepo):
    # A branch whose legacy module no longer defines any function: nothing to map the fix onto.
    run_git(acme_repo.path, "checkout", "-q", "-b", "release/2020.1", acme_repo.branch_2021)
    (acme_repo.path / "acme_engine/legacy/billing_legacy.py").write_text('"""Removed in 2020.1."""\n')
    run_git(acme_repo.path, "commit", "-q", "-am", "remove legacy function")
    run_git(acme_repo.path, "checkout", "-q", acme_repo.trunk)

    adapter = RecordingRenameAdapter()
    [result] = backport_fix(acme_repo.path, acme_repo.fix_sha, ["release/2020.1"], adapter)
    assert result.outcome == "needs_human"
    assert "no counterpart" in result.reason
    assert adapter.calls == []


def test_graph_pauses_at_approval_then_resumes(acme_repo: AcmeRepo):
    graph = build_backport_graph(RecordingRenameAdapter(), checkpointer=MemorySaver())
    config = {"configurable": {"thread_id": "ACME-123-II1"}}
    state = {
        "repo_path": str(acme_repo.path),
        "fix_sha": acme_repo.fix_sha,
        "ticket": "ACME-123",
        "affected_versions": ["2021.3", "2022.3"],
        "eol": [],
    }

    paused = graph.invoke(state, config)
    [interrupt] = paused["__interrupt__"]
    records = interrupt.value["pr_records"]
    assert [r["branch"] for r in records] == ["release/2022.3", "release/2021.3"]
    assert [r["outcome"] for r in records] == ["clean", "adapted"]
    assert all(r["awaiting_code_owner"] is True for r in records)

    done = graph.invoke(Command(resume={"approved_by": "code-owner"}), config)
    assert done["approval"] == {"approved_by": "code-owner"}


def test_failed_on_assertion_distinguishes_assertion_from_errors():
    assert failed_on_assertion(_TestRun(passed=False, returncode=1, output_tail="test.py:4: AssertionError\n1 failed"))
    assert not failed_on_assertion(_TestRun(passed=False, returncode=1, output_tail="test.py:4: NameError\n1 failed"))
    assert not failed_on_assertion(_TestRun(passed=False, returncode=2, output_tail="ERROR collecting\nImportError"))
    assert not failed_on_assertion(_TestRun(passed=False, returncode=4, output_tail="usage error"))
    assert not failed_on_assertion(_TestRun(passed=False, returncode=5, output_tail="no tests ran"))
    assert not failed_on_assertion(_TestRun(passed=True, returncode=0, output_tail="1 passed"))


def test_backport_needs_human_when_ported_test_raises_name_error(acme_repo: AcmeRepo):
    run_git(acme_repo.path, "checkout", "-q", "-b", "fix/name-error", acme_repo.branch_2022)
    (acme_repo.path / "acme_engine/billing.py").write_text(
        '"""Invoice maths for Acme Engine (synthetic)."""\n\n\n' + FIXED_FUNCTION,
        encoding="utf-8",
    )
    (acme_repo.path / "tests/test_billing.py").write_text(
        "from acme_engine.billing import compute_invoice_total\n\n"
        "EXPECTED_TOTAL = 0.38\n\n\n"
        "def test_single_line_with_tax():\n"
        "    assert compute_invoice_total([100.0], 0.2) == 120.0\n\n\n"
        "def test_uses_missing_module_constant():\n"
        "    assert compute_invoice_total([0.125, 0.125, 0.125], 0.0) == EXPECTED_TOTAL\n",
        encoding="utf-8",
    )
    bad_fix_sha = commit_all(acme_repo.path, "ACME-124: fix with module-level constant in test")
    run_git(acme_repo.path, "checkout", "-q", acme_repo.trunk)

    adapter = RecordingRenameAdapter()
    [result] = backport_fix(acme_repo.path, bad_fix_sha, ["release/2021.3"], adapter, ticket="ACME-124")
    assert result.outcome == "needs_human"
    assert result.reason.startswith("regression failed for the wrong reason:")
    assert result.bug_reproduced is False
    assert adapter.calls == []


def test_backport_preserves_test_file_imports_like_pytest_approx(acme_repo: AcmeRepo):
    run_git(acme_repo.path, "checkout", "-q", "-b", "fix/approx-import", acme_repo.branch_2022)
    (acme_repo.path / "acme_engine/billing.py").write_text(
        '"""Invoice maths for Acme Engine (synthetic)."""\n\n\n' + FIXED_FUNCTION,
        encoding="utf-8",
    )
    (acme_repo.path / "tests/test_billing.py").write_text(
        "import pytest\n"
        "from acme_engine.billing import compute_invoice_total\n\n\n"
        "def test_single_line_with_tax():\n"
        "    assert compute_invoice_total([100.0], 0.2) == 120.0\n\n\n"
        "def test_rounds_once_with_approx():\n"
        "    assert compute_invoice_total([0.125, 0.125, 0.125], 0.0) == pytest.approx(0.38)\n",
        encoding="utf-8",
    )
    approx_fix_sha = commit_all(acme_repo.path, "ACME-125: fix with pytest.approx regression test")
    run_git(acme_repo.path, "checkout", "-q", acme_repo.trunk)

    source, extra_imports = added_test_source(acme_repo.path, approx_fix_sha)
    assert "import pytest" in extra_imports
    assert all("compute_invoice_total" not in stmt for stmt in extra_imports)
    assert "pytest.approx(0.38)" in source

    adapter = RecordingRenameAdapter()
    [result] = backport_fix(acme_repo.path, approx_fix_sha, ["release/2021.3"], adapter, ticket="ACME-125")
    assert result.outcome == "adapted"
    assert result.bug_reproduced is True
    assert result.regression_passes is True
    assert result.tests_passed is True
    ported_file = _file_on(acme_repo, result.work_branch, REGRESSION_PATH)
    assert "import pytest\n" in ported_file
    assert "from acme_engine.legacy.billing_legacy import calc_invoice_total\n" in ported_file
    assert "calc_invoice_total([0.125, 0.125, 0.125], 0.0) == pytest.approx(0.38)" in ported_file
