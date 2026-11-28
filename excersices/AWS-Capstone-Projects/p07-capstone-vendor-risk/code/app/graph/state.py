"""Graph state for one review. Every value is a plain str, bool, float, list, dict or None, so checkpoints stay JSON-safe.

Nodes rebuild Pydantic objects from these when they need them. Keys differ from node names, because LangGraph
rejects a node whose name is also a state key (so the level is 'risk', not 'risk_level').
"""

from typing import Any, TypedDict


class ReviewState(TypedDict, total=False):
    user_id: str  # from the run config (the authenticated caller), never from the model
    review_id: str  # the thread id
    vendor: dict[str, Any]
    requirements: list[dict[str, Any]]
    answers: dict[str, dict[str, str]]  # requirement_id -> {control: "yes" | "no"}
    policy_findings: list[dict[str, Any]]  # one per must-have requirement, after the policy grader
    route_research: bool  # router decision, written by rule_match
    route_reason: str
    findings: list[dict[str, Any]]  # one per requirement, rules first
    checks: list[dict[str, Any]]
    research_errors: list[str]  # exception type names only, plus the attempt count when a transient error was retried
    stopped_reason: str | None  # set by run_checks when the search budget or the clock stopped research
    risk: str  # "low" | "medium" | "high"
    needs_human_approval: bool
    drafts: list[dict[str, Any]]  # questionnaire items
    approval_status: str
    reviewer_id: str | None
    approval_error: str | None  # the last refusal; the approval node pauses again and shows it
    review: dict[str, Any]  # the final RiskReview as JSON
