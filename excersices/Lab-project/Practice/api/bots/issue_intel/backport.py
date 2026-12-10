"""Plain-Python backport orchestrator.

Per target branch: find the counterpart of the fixed function -> port the fix's regression test to it ->
reproduce the bug (ported test must FAIL) -> apply the fix (cherry-pick, or adapter on conflict) ->
run the ported test (must PASS) and the full suite -> classify clean / adapted / needs_human.
"""

from __future__ import annotations

import ast
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
import re

from bots.issue_intel.ast_map import Match, find_counterpart, list_functions
from bots.issue_intel.gitops import (
    TestRun,
    abort_cherry_pick,
    branch_diff,
    cherry_pick,
    commit_all,
    read_python_files,
    run_git,
    run_tests,
    show_patch,
    start_work_branch,
)
from bots.issue_intel.schemas import BackportOutcome, BranchResult

# (original fix patch, counterpart match on the target branch, target file source) -> new file source or None
Adapter = Callable[[str, Match, str], str | None]

REGRESSION_PATH = "tests/test_acme123_regression.py"
_HUNK_HEADER = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+", re.MULTILINE)


@dataclass(frozen=True)
class FixTarget:
    """The function on trunk that the fix changed, as it was before the fix."""

    path: str
    name: str
    source: str


def locate_fixed_functions(repo: Path, fix_sha: str) -> list[FixTarget]:
    """Return ALL non-test functions whose pre-fix lines overlap the fix's changed lines."""
    changed_files = run_git(repo, "show", "--name-only", "--format=", fix_sha).stdout.split()
    targets: list[FixTarget] = []
    for path in changed_files:
        if not path.endswith(".py") or path.startswith("tests/"):
            continue
        old = run_git(repo, "show", f"{fix_sha}^:{path}", check=False)
        if old.returncode != 0:
            continue
        hunks = run_git(repo, "show", "-U0", "--format=", fix_sha, "--", path).stdout
        touched: set[int] = set()
        for match in _HUNK_HEADER.finditer(hunks):
            start = int(match.group(1))
            count = int(match.group(2)) if match.group(2) is not None else 1
            touched.update(range(start, start + max(count, 1)))
        old_lines = old.stdout.splitlines()
        for info in sorted(list_functions(old.stdout).values(), key=lambda f: f.lineno):
            if touched & set(range(info.lineno, info.end_lineno + 1)):
                source = "\n".join(old_lines[info.lineno - 1 : info.end_lineno]) + "\n"
                targets.append(FixTarget(path=path, name=info.name, source=source))
    if not targets:
        raise ValueError(f"fix {fix_sha} changes no function in non-test Python files")
    return targets


def locate_fixed_function(repo: Path, fix_sha: str) -> FixTarget:
    """Return the first non-test function whose pre-fix lines overlap the fix's changed lines."""
    return locate_fixed_functions(repo, fix_sha)[0]


def _test_function_names(source: str) -> set[str]:
    return {n.name for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)}


def _filter_import_node(
    node: ast.Import | ast.ImportFrom,
    source: str,
    exclude_names: set[str],
) -> str | None:
    """Return the import statement source without `exclude_names`, or None if nothing remains."""
    if isinstance(node, ast.Import):
        return ast.get_source_segment(source, node) or ast.unparse(node)
    kept = [alias for alias in node.names if alias.name not in exclude_names]
    if not kept:
        return None
    if len(kept) == len(node.names):
        return ast.get_source_segment(source, node) or ast.unparse(node)
    prefix = "." * node.level + (node.module or "")
    rendered = ", ".join(
        f"{alias.name} as {alias.asname}" if alias.asname else alias.name
        for alias in kept
    )
    return f"from {prefix} import {rendered}"


def _filter_import_lines(import_lines: Sequence[str], exclude_names: set[str]) -> list[str]:
    kept: list[str] = []
    seen: set[str] = set()
    for stmt in import_lines:
        tree = ast.parse(stmt)
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                filtered = _filter_import_node(node, stmt, exclude_names)
                if filtered and filtered not in seen:
                    seen.add(filtered)
                    kept.append(filtered)
    return kept


def added_test_source(
    repo: Path,
    fix_sha: str,
    *,
    exclude_names: Sequence[str] | None = None,
) -> tuple[str, list[str]]:
    """Return `(test_functions_source, extra_imports)` for the regression tests added by `fix_sha`.

    Module-level imports from each touched test file are kept (except imports of the fixed
    function(s), which `port_regression_test` rewrites to the target branch's counterpart).
    """
    if exclude_names is None:
        try:
            excluded = {t.name for t in locate_fixed_functions(repo, fix_sha)}
        except ValueError:
            excluded = set()
    else:
        excluded = set(exclude_names)

    changed = run_git(repo, "show", "--name-only", "--format=", fix_sha).stdout.split()
    chunks: list[str] = []
    extra_imports: list[str] = []
    seen_imports: set[str] = set()
    for path in changed:
        if not (path.startswith("tests/") and path.endswith(".py")):
            continue
        post = run_git(repo, "show", f"{fix_sha}:{path}").stdout
        pre = run_git(repo, "show", f"{fix_sha}^:{path}", check=False)
        before = _test_function_names(pre.stdout) if pre.returncode == 0 else set()
        tree = ast.parse(post)
        file_chunks: list[str] = []
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_") and node.name not in before:
                segment = ast.get_source_segment(post, node)
                if segment is not None:
                    file_chunks.append(segment)
        if not file_chunks:
            continue
        chunks.extend(file_chunks)
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                stmt = _filter_import_node(node, post, excluded)
                if stmt and stmt not in seen_imports:
                    seen_imports.add(stmt)
                    extra_imports.append(stmt)
    return "\n\n\n".join(chunks) + "\n", extra_imports


def port_regression_test(
    test_source: str,
    match: Match,
    trunk_name: str = "compute_invoice_total",
    *,
    replacements: Sequence[tuple[str, Match]] | None = None,
    extra_imports: Sequence[str] = (),
) -> str:
    """Rewrite the fix's regression test for counterpart(s): import paths from `match.path`, names `match.name`."""
    pairs = list(replacements) if replacements is not None else [(trunk_name, match)]
    rename_map = {src_name: target_match.name for src_name, target_match in pairs}
    if rename_map:
        pattern = re.compile(r"\b(" + "|".join(re.escape(name) for name in rename_map) + r")\b")
        body = pattern.sub(lambda m: rename_map[m.group(1)], test_source).rstrip()
    else:
        body = test_source.rstrip()

    imports_by_module: dict[str, list[str]] = {}
    for _, target_match in pairs:
        module = target_match.path.removesuffix(".py").replace("/", ".")
        names = imports_by_module.setdefault(module, [])
        if target_match.name not in names:
            names.append(target_match.name)
    counterpart_imports = [f"from {mod} import {', '.join(names)}" for mod, names in imports_by_module.items()]

    filtered_extra = _filter_import_lines(extra_imports, set(rename_map))
    future_imports = [line for line in filtered_extra if line.startswith("from __future__ import")]
    other_extra = [line for line in filtered_extra if not line.startswith("from __future__ import")]
    import_lines = future_imports + other_extra + counterpart_imports
    ported = "\n".join(import_lines) + f"\n\n\n{body}\n"
    ast.parse(ported)  # fail fast if the rewrite broke the module
    return ported


# PATCH-POINT G1-a: what counts as a valid reproduction
def failed_on_assertion(run: TestRun) -> bool:
    """Return True only when pytest ran the test and failed on an AssertionError.

    Exit code 1 means tests ran and failed (not 2=collection/interrupted, 4=usage, 5=no tests,
    -1=timeout). Requiring `AssertionError` prevents ImportError/NameError crashes from being
    treated as a reproduced bug.
    """
    return not run.passed and run.returncode == 1 and "AssertionError" in run.output_tail


def _run_regression(repo: Path, ported: str, *, keep: bool) -> TestRun:
    """Write the ported test, run it alone, and delete it again unless `keep` is set."""
    path = repo / REGRESSION_PATH
    path.write_text(ported, encoding="utf-8")
    try:
        return run_tests(repo, REGRESSION_PATH)
    finally:
        if not keep:
            path.unlink()


def _last_line(output: str) -> str:
    lines = output.splitlines()
    return lines[-1] if lines else ""


def _finish(
    repo: Path,
    branch: str,
    work: str,
    *,
    ported: str,
    counterpart_path: str,
    adapted: bool,
    files: str,
    ticket: str,
) -> BranchResult:
    """After the fix is applied: commit the ported test, run it alone and the full suite, classify."""
    regression = _run_regression(repo, ported, keep=True)
    if run_git(repo, "status", "--porcelain").stdout.strip():
        commit_all(repo, f"{ticket}: carry regression test to {branch}")
    full = run_tests(repo)
    diff = branch_diff(repo, branch, work)
    common = {
        "branch": branch,
        "work_branch": work,
        "tests_passed": full.passed,
        "counterpart_path": counterpart_path,
        "diff": diff,
        "bug_reproduced": True,
        "regression_passes": regression.passed,
    }
    if not regression.passed:
        return BranchResult(
            outcome=BackportOutcome.needs_human,
            reason=f"regression still failing on {branch}: {_last_line(regression.output_tail)}",
            **common,
        )
    if not full.passed:
        return BranchResult(
            outcome=BackportOutcome.needs_human,
            reason=f"tests fail on {branch}: {_last_line(full.output_tail)}",
            **common,
        )
    if adapted:
        reason = f"conflict in {files} adapted at {counterpart_path}; regression fails before and passes after; suite green"
        return BranchResult(outcome=BackportOutcome.adapted, reason=reason, **common)
    reason = "cherry-pick applied cleanly; regression fails before and passes after; suite green"
    return BranchResult(outcome=BackportOutcome.clean, reason=reason, **common)


def _backport_one(
    repo: Path,
    fix_sha: str,
    branch: str,
    targets: Sequence[FixTarget],
    original_patch: str,
    adapter: Adapter,
    ticket: str,
    test_source: str,
    test_imports: Sequence[str] = (),
) -> BranchResult:
    work = start_work_branch(repo, branch, ticket)
    candidates = read_python_files(repo, branch)

    pairs: list[tuple[FixTarget, Match]] = []
    for target in targets:
        match = find_counterpart(target.name, target.source, candidates)
        if match is None:
            return BranchResult(
                branch=branch,
                outcome=BackportOutcome.needs_human,
                work_branch=work,
                reason=f"no counterpart for {target.name} on {branch}",
            )
        pairs.append((target, match))

    primary_match = pairs[0][1]
    ported = port_regression_test(
        test_source,
        primary_match,
        replacements=[(t.name, m) for t, m in pairs],
        extra_imports=test_imports,
    )
    pre_fix = _run_regression(repo, ported, keep=False)
    if pre_fix.passed:
        return BranchResult(
            branch=branch,
            outcome=BackportOutcome.needs_human,
            work_branch=work,
            reason=f"fix did not reproduce on {branch}: ported regression already passes",
            counterpart_path=primary_match.path,
        )
    if not failed_on_assertion(pre_fix):
        return BranchResult(
            branch=branch,
            outcome=BackportOutcome.needs_human,
            work_branch=work,
            reason=f"regression failed for the wrong reason: {_last_line(pre_fix.output_tail)}",
            counterpart_path=primary_match.path,
        )

    picked = cherry_pick(repo, fix_sha, branch, ticket)
    if picked.status == "clean":
        return _finish(
            repo, branch, work, ported=ported, counterpart_path=primary_match.path,
            adapted=False, files="", ticket=ticket,
        )

    abort_cherry_pick(repo)
    files = ", ".join(picked.conflicted_files)
    adapted_names: list[str] = []
    for _, match in pairs:
        target_file = repo / match.path
        current = target_file.read_text(encoding="utf-8")
        new_source = adapter(original_patch, match, current)
        if new_source is None:
            run_git(repo, "checkout", "--", ".")
            return BranchResult(
                branch=branch,
                outcome=BackportOutcome.needs_human,
                work_branch=work,
                reason=f"adapter declined to adapt {match.path}::{match.name}",
                counterpart_path=match.path,
                bug_reproduced=True,
            )
        if new_source == current:
            run_git(repo, "checkout", "--", ".")
            return BranchResult(
                branch=branch,
                outcome=BackportOutcome.needs_human,
                work_branch=work,
                reason=f"adapter returned {match.path} unchanged",
                counterpart_path=match.path,
                bug_reproduced=True,
            )
        target_file.write_text(new_source, encoding="utf-8")
        adapted_names.append(match.name)

    commit_all(repo, f"{ticket}: adapt fix to {', '.join(adapted_names)} on {branch}")
    return _finish(
        repo, branch, work, ported=ported, counterpart_path=primary_match.path,
        adapted=True, files=files, ticket=ticket,
    )


def backport_fix(
    repo: Path,
    fix_sha: str,
    targets: list[str],
    adapter: Adapter,  # PATCH-POINT II1-c: LLM hunk adapter goes here (AI chunk)
    *,
    ticket: str = "ACME-123",
) -> list[BranchResult]:
    """Backport `fix_sha` to each target and return one BranchResult per branch, in order."""
    fixed_targets = locate_fixed_functions(repo, fix_sha)
    original_patch = show_patch(repo, fix_sha)
    test_source, test_imports = added_test_source(
        repo,
        fix_sha,
        exclude_names=[t.name for t in fixed_targets],
    )
    return [
        _backport_one(
            repo, fix_sha, branch, fixed_targets, original_patch, adapter, ticket, test_source, test_imports
        )
        for branch in targets
    ]
