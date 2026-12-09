"""LangGraph wrapper around the backport orchestrator: select -> backport each -> code-owner approval."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from bots.issue_intel.backport import Adapter, backport_fix
from bots.issue_intel.branch_select import select_targets
from bots.issue_intel.gitops import list_branches
from bots.issue_intel.schemas import BranchResult, PRRecord
from bots.issue_intel.state import BackportState


def build_backport_graph(
    adapter: Adapter,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
    *,
    include_approval: bool = True,
) -> Any:
    """Compile the backport graph. When `include_approval` is True, pauses with `interrupt()` before merge."""

    def select_branches(state: BackportState) -> dict[str, Any]:
        repo = Path(state["repo_path"])
        targets = select_targets(
            state["affected_versions"],
            list_branches(repo),
            set(state.get("eol", [])),
        )
        return {"targets": targets}

    def backport_each(state: BackportState) -> dict[str, Any]:
        results = backport_fix(
            Path(state["repo_path"]),
            state["fix_sha"],
            state["targets"],
            adapter,
            ticket=state.get("ticket", "ACME-123"),
        )
        return {"results": [r.model_dump(mode="json") for r in results]}

    def approval(state: BackportState) -> dict[str, Any]:
        # Pure computation only above the interrupt: this node re-runs from the top on resume.
        records = [
            PRRecord(
                branch=r.branch,
                outcome=r.outcome,
                diff=r.diff,
                tests_passed=r.tests_passed,
            ).model_dump(mode="json")
            for r in (BranchResult.model_validate(d) for d in state["results"])
        ]
        decision = interrupt({"pr_records": records})
        return {"pr_records": records, "approval": decision}

    graph = StateGraph(BackportState)
    graph.add_node("select_branches", select_branches)
    graph.add_node("backport_each", backport_each)
    graph.add_edge(START, "select_branches")
    graph.add_edge("select_branches", "backport_each")
    if include_approval:
        graph.add_node("approval", approval)
        graph.add_edge("backport_each", "approval")
        graph.add_edge("approval", END)
    else:
        graph.add_edge("backport_each", END)
    return graph.compile(checkpointer=checkpointer)
