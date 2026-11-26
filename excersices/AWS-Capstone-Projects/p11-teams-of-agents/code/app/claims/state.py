"""Claims graph state. JSON-safe values only; Decimal amounts are stored as text."""

import operator
from typing import Annotated, Any, TypedDict


class ClaimState(TypedDict, total=False):
    claim_id: str
    claim: dict[str, Any]           # raw claim row, validated by ClaimInput in each node
    category: str                   # intake (LLM, enum-checked)
    doc: dict[str, Any]             # extractor: items and printed total, amounts as text
    findings: list[dict[str, Any]]  # matcher: every finding has a clause_id that exists
    coverage: dict[str, Any]        # coverage checker: verdict and per-item rows
    payable: dict[str, Any]         # payable calculator output (Decimal as text)
    fraud: dict[str, Any]           # fraud rule hits and optional LLM opinion
    proposal: dict[str, Any]        # outcome approve|reject, amount, reasons, hash
    approval: dict[str, Any]        # set only after a human resumes a rejection
    outcome: dict[str, Any]         # the settled record written to the ledger
    status: str                     # "escalated" only when a node exhausted its retries
    escalation: dict[str, Any]
    audit: Annotated[list[dict[str, Any]], operator.add]
