"""Pydantic models for backport outcomes and per-branch PR records."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class BackportOutcome(StrEnum):
    """How one target branch ended up."""

    clean = "clean"  # cherry-pick applied and tests pass
    adapted = "adapted"  # conflict resolved by the adapter and tests pass
    needs_human = "needs_human"  # no counterpart, adapter declined, or tests fail


class BranchResult(BaseModel):
    """What happened on one target branch."""

    branch: str
    outcome: BackportOutcome
    work_branch: str
    reason: str
    tests_passed: bool | None = None
    counterpart_path: str | None = None
    diff: str = ""
    # The ported ACME-123 regression test must fail before the fix is applied and pass after.
    bug_reproduced: bool = False
    regression_passes: bool = False


class PRRecord(BaseModel):
    """One PR-style record per branch, waiting for code-owner approval."""

    branch: str
    outcome: BackportOutcome
    diff: str
    tests_passed: bool | None
    awaiting_code_owner: bool = Field(default=True)
