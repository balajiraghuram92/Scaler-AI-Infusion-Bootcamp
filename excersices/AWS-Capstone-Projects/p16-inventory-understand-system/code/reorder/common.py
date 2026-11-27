"""Shared pieces of the reorder maths: the Result type, the input rules and unit rounding. No I/O.

Rounding rule for every unit quantity: round UP to the next whole unit (ROUND_CEILING).
Rounding down can leave the shelf empty before the next delivery. See docs/adr/ADR-001.

Use Decimal, never float: Decimal(0.1) is not 0.1. Floats are refused with an error value.
Bad input returns Result(error=...) instead of raising, so an agent or a CSV row with a typo gets a value it can report.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_CEILING, Decimal
from typing import Any


@dataclass(frozen=True)
class Result:
    value: Any = None  # a Decimal, or a Decision from reorder/decision.py
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def _to_decimal(name: str, raw: Any) -> Decimal | str:
    if isinstance(raw, (bool, float)):
        return f"{name} must be a Decimal or int, not {type(raw).__name__}"
    try:
        return Decimal(raw)
    except (ArithmeticError, TypeError, ValueError):
        return f"{name} must be a number, got {raw!r}"


def _prepare(
    values: dict[str, Any], positive: frozenset[str] = frozenset()
) -> tuple[dict[str, Decimal], str | None]:
    """Convert every input to Decimal. Reject NaN, negatives, and zero where the name is in `positive`."""
    prepared: dict[str, Decimal] = {}
    for name, raw in values.items():
        number = _to_decimal(name, raw)
        if isinstance(number, str):
            return {}, number
        if not number.is_finite():
            return {}, f"{name} must be a finite number"
        if number < 0:
            return {}, f"{name} must be zero or more, got {number}"
        if name in positive and number == 0:
            return {}, f"{name} must be above zero"
        prepared[name] = number
    return prepared, None


def _round_up(value: Decimal) -> Decimal:
    return value.to_integral_value(rounding=ROUND_CEILING)
