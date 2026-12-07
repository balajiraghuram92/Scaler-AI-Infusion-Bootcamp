"""Graph state. Parallel analysts write different keys, so no reducers are needed."""

from typing import Any, TypedDict


class NPSState(TypedDict, total=False):
    message: str                       # the leader's question
    settings: dict[str, Any]           # scenario, focus, rates (from CHURN_SCENARIOS)
    run_error: str                     # set when the survey cannot be scored; graph ends
    score_report: dict[str, Any]
    voc_report: dict[str, Any]
    churn_report: dict[str, Any]
    action_plan: dict[str, Any]
    alert: dict[str, Any]              # {"level": "RED", "reasons": [...]}
    writer_attempts: int
    brief: str
    fact_check: dict[str, Any]         # {"passed": bool, "failures": [...], "checked": int}
    reply: str                         # the only text the chat streams
    approved: bool
    approval_status: str               # approved | rejected | stale
    approval_hash: str
    callbacks: list[dict[str, Any]]
