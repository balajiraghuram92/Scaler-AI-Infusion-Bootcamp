"""Graph state. Plain dict values keep checkpoints JSON-safe."""
from typing import Any, TypedDict


class KycState(TypedDict, total=False):
    applicant: dict[str, Any]
    case_ref: str
    findings: list[dict[str, Any]]
    rationale: str
    rationale_valid: bool
    llm_suggestion: str | None
    llm_usage: dict[str, int]
    decision: dict[str, Any]
