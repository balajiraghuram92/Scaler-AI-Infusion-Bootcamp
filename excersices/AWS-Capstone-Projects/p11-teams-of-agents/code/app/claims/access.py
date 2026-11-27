"""Least privilege for claim nodes: each node may write only the state keys it owns.

The graph hands every node the full state, so reads are not filtered here (open item in code/README.md).
Writes are checked: `enforce_writes` wraps a node and raises PermissionError if its update touches another node's key.
"""

from langchain_core.runnables import RunnableConfig
from collections.abc import Callable
from typing import Any

# Keys every node may set: the audit trail, the run status and the escalation record.
SHARED_KEYS = frozenset({"audit", "status", "escalation"})

# Which state keys each node reads (documentation and tests; see the module docstring for reads).
DATA_ACCESS: dict[str, frozenset[str]] = {
    "intake": frozenset({"claim"}),
    "extract": frozenset({"claim"}),
    "match_policy": frozenset({"doc"}),
    "check_coverage": frozenset({"claim", "findings", "doc", "category"}),
    "calculate_payable": frozenset({"claim", "coverage", "doc"}),
    "flag_fraud": frozenset({"claim", "doc", "category", "proposal"}),
    "fraud_debate": frozenset({"claim", "fraud", "category", "proposal"}),
    "human_approval": frozenset({"proposal"}),
    "settle": frozenset({"claim", "proposal", "approval", "payable", "audit"}),
}

# Which state keys each node writes. A node that writes anything else is a bug.
OWNED_FIELDS: dict[str, frozenset[str]] = {
    "intake": frozenset({"category"}),
    "extract": frozenset({"doc"}),
    "match_policy": frozenset({"findings"}),
    "check_coverage": frozenset({"coverage"}),
    "calculate_payable": frozenset({"payable", "proposal"}),
    "flag_fraud": frozenset({"fraud", "proposal"}),
    "fraud_debate": frozenset({"fraud"}),  # adds the referral under fraud["debate"]; never touches proposal
    "human_approval": frozenset({"approval"}),
    "settle": frozenset({"outcome"}),
}


def scoped_view(state: dict[str, Any], node: str) -> dict[str, Any]:
    """Only the keys this node may read. An unknown node name raises KeyError."""
    allowed = DATA_ACCESS[node]
    return {key: state[key] for key in allowed if key in state}


def write_update(node: str, update: dict[str, Any]) -> dict[str, Any]:
    """Return the update unchanged if every key is owned by the node or shared; otherwise refuse it."""
    illegal = set(update) - OWNED_FIELDS[node] - SHARED_KEYS
    if illegal:
        raise PermissionError(f"{node} may not write {sorted(illegal)}")
    return update


def enforce_writes(name: str, fn: Callable[[dict[str, Any], Any], dict[str, Any]]):
    """Wrap a node so its update is checked before the graph sees it."""

    def run(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        return write_update(name, fn(state, config))

    return run
