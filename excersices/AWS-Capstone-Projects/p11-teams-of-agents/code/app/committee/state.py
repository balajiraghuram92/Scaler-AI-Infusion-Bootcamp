"""Committee graph state. Holds JSON-safe values only (strings, numbers, lists, dicts)."""

import operator
from typing import Annotated, Any, TypedDict


class CommitteeState(TypedDict, total=False):
    case_id: str
    company_id: str
    position_pct: str                                # Decimal sent as text
    conviction: str                                  # 0 to 1, sent as text; default 1 (sizing flag only)
    current_exposure_pct: str                        # sum of open positions, % of NAV; default 0
    company: dict[str, Any]                          # research output (facts)
    rounds: int                                      # debate rounds completed (max 2)
    transcript: Annotated[list[dict[str, Any]], operator.add]
    focus_seat: str                                  # contract-net winner (allocate flag only)
    contract_net: dict[str, Any]                     # task and bids, confidences as text
    sized_pct: str                                   # position after sizing (sizing flag only)
    negotiation: dict[str, Any]                      # history and outcome (sizing and negotiation flags)
    risk: dict[str, Any]                             # RiskReport as dict
    verdict: dict[str, Any]                          # chair output, final decision after risk gate and review
    record: dict[str, Any]                           # the decision record that was written
    record_path: str
    retention_due: list[str]                         # file names only; dry run (retention flag only)
    exported_spans: int                              # count of spans sent to the sink (export flag only)
    status: str                                      # "escalated" only when a node exhausted its retries
    escalation: dict[str, Any]
    audit: Annotated[list[dict[str, Any]], operator.add]
