"""Shared pieces of the reorder maths: the Result type, the input rules and unit rounding. No I/O.

Rounding rule for every unit quantity: round UP to the next whole unit (ROUND_CEILING).
Rounding down can leave the shelf empty before the next delivery. See docs/adr/ADR-001.

Use Decimal or int, never float or text: Decimal(0.1) is not 0.1, and "12" is refused (strict, decided 28 Nov).
Floats, bools and strings are refused with an error value.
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
    """Strict input rule (decided 28 Nov): only a real int or Decimal is a number. Text is refused, even "12"."""
    if isinstance(raw, bool):  # bool is a subclass of int, so check it first
        return f"{name} must be a Decimal or int, not bool"
    if isinstance(raw, float):
        return f"{name} must be a Decimal or int, not float"
    if isinstance(raw, str):
        return f"{name} must be a number, not text: got {raw!r}. Pass the number itself, for example 12 and not '12'"
    if isinstance(raw, Decimal):
        return raw
    if isinstance(raw, int):
        return Decimal(raw)
    return f"{name} must be a Decimal or int, not {type(raw).__name__}"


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
