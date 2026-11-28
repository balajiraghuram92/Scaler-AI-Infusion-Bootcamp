"""Negotiation (site 9.x, 'negotiation and scoring' for discretionary sizing). The PM concedes half the gap to the risk
officer's limit each round. Agreement within a tolerance gives the PM's conceded size. No agreement in the round limit
gives the risk officer's size and marks the case for review. The cap is enforced in code and always applies."""

from decimal import ROUND_DOWN, Decimal
from typing import Any

STEP = Decimal("0.1")


def negotiate(pm_pct: Decimal, risk_pct: Decimal, cap_pct: Decimal, max_rounds: int = 3,
              tolerance: Decimal = Decimal("0.1")) -> dict[str, Any]:
    if cap_pct <= 0 or max_rounds < 1 or pm_pct < 0 or risk_pct < 0:
        raise ValueError("cap must be positive, sizes cannot be negative, and at least one round is needed")
    history: list[str] = []
    current = pm_pct
    for round_no in range(1, max_rounds + 1):
        history.append(str(current.quantize(STEP, rounding=ROUND_DOWN)))
        if abs(current - risk_pct) <= tolerance:
            size = min(current, cap_pct).quantize(STEP, rounding=ROUND_DOWN)
            return {"agreed": True, "size_pct": str(size), "rounds": round_no, "history": history}
        current = current - (current - risk_pct) / 2  # the PM concedes half the gap
    fallback = min(risk_pct, cap_pct).quantize(STEP, rounding=ROUND_DOWN)
    return {"agreed": False, "size_pct": str(fallback), "rounds": max_rounds, "history": history,
            "needs_review": True}
