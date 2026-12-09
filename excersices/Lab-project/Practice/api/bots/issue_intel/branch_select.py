"""Choose which release branches receive a backport."""

from __future__ import annotations


def _as_branch(version_or_branch: str) -> str:
    """Accept either `2022.3` or `release/2022.3` and return the branch name."""
    return version_or_branch if version_or_branch.startswith("release/") else f"release/{version_or_branch}"


def _version_key(branch: str) -> tuple[int, ...]:
    """Numeric sort key for `release/<year>.<minor>` (so 2021.10 > 2021.9)."""
    try:
        return tuple(int(part) for part in branch.removeprefix("release/").split("."))
    except ValueError as exc:
        raise ValueError(f"unparseable release branch name: {branch!r}") from exc


def select_targets(affected_versions: list[str], branches: list[str], eol: set[str]) -> list[str]:
    """Return `release/<v>` branches that exist, are affected and are not EOL, newest first.

    `main` is never a target: it already carries the fix. EOL entries may be versions or branches.
    """
    affected = {_as_branch(v) for v in affected_versions}
    eol_branches = {_as_branch(v) for v in eol}
    # PATCH-POINT II1-a: selection rule. Today: exists AND affected AND not EOL, newest first.
    picked = {b for b in branches if b.startswith("release/") and b in affected and b not in eol_branches}
    return sorted(picked, key=_version_key, reverse=True)
