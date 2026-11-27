"""Human-review gates and deadlines, read from config. Changing a threshold is a JSON edit, not a code edit."""

import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from app.claims.money import parse_amount

ACK_DAYS = 15      # site: acknowledge a claim in about 15 days (varies by state)
RESOLVE_DAYS = 45  # site: resolve in about 30 to 45 days; the stricter end is used here


@dataclass(frozen=True)
class Gates:
    high_value: Decimal = Decimal("200000.00")  # approvals above this pause for a senior reviewer
    review_partial_coverage: bool = False       # off by default; gates.json turns it on (a partly covered claim pauses)
    regulated_categories: tuple[str, ...] = ()  # categories that always pause for a reviewer


def load_gates(path: Path) -> Gates:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return Gates(
        high_value=parse_amount(raw["high_value"]),
        review_partial_coverage=bool(raw["review_partial_coverage"]),
        regulated_categories=tuple(raw["regulated_categories"]),
    )


def gate_reasons(state: dict[str, Any], gates: Gates) -> list[str]:
    """Why an approval must pause for a person. Rejections always pause already, so the gates only add pauses to approvals."""
    proposal = state.get("proposal") or {}
    if proposal.get("outcome") != "approve":
        return []
    reasons: list[str] = []
    if Decimal(str(proposal.get("amount", "0"))) > gates.high_value:
        reasons.append("HIGH_VALUE")
    if gates.review_partial_coverage and (state.get("coverage") or {}).get("verdict") == "partially_covered":
        reasons.append("PARTIAL_COVERAGE")
    if state.get("category") in gates.regulated_categories:
        reasons.append("REGULATED_CATEGORY")
    return reasons


def deadline_status(received: date, today: date, acknowledged: bool, resolved: bool) -> str:
    """'closed', 'ack_overdue', 'resolve_overdue' or 'ok', so the team can act before a deadline is missed."""
    if resolved:
        return "closed"
    age = (today - received).days
    if not acknowledged and age > ACK_DAYS:
        return "ack_overdue"
    if age > RESOLVE_DAYS:
        return "resolve_overdue"
    return "ok"
