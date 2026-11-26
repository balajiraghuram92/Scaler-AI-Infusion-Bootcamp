"""Committee graph state. Holds JSON-safe values only (strings, numbers, lists, dicts)."""

import operator
from typing import Annotated, Any, TypedDict


class CommitteeState(TypedDict, total=False):
    case_id: str
    company_id: str
    position_pct: str                                # Decimal sent as text
    company: dict[str, Any]                          # research output (facts)
    rounds: int                                      # debate rounds completed (max 2)
    transcript: Annotated[list[dict[str, Any]], operator.add]
    risk: dict[str, Any]                             # RiskReport as dict
    verdict: dict[str, Any]                          # chair output, final decision after risk gate
    record: dict[str, Any]                           # the decision record that was written
    record_path: str
    status: str                                      # "escalated" only when a node exhausted its retries
    escalation: dict[str, Any]
    audit: Annotated[list[dict[str, Any]], operator.add]
