"""Money in plain Python: Decimal only, rounded to paise with ROUND_HALF_UP. The LLM never sees or changes these numbers."""

from dataclasses import asdict, dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

PAISE = Decimal("0.01")
HUNDRED = Decimal("100")
ZERO = Decimal("0.00")


def q(value: Decimal) -> Decimal:
    return value.quantize(PAISE, rounding=ROUND_HALF_UP)


def money_str(value: Decimal) -> str:
    return str(q(value))


def parse_amount(text: str) -> Decimal:
    try:
        value = Decimal(str(text).strip())
    except InvalidOperation as exc:
        raise ValueError(f"not an amount: {text!r}") from exc
    if not value.is_finite() or value < 0 or value != q(value):
        raise ValueError(f"need a non-negative amount with at most 2 decimals: {text!r}")
    return value


def sum_amounts(texts: list[str]) -> Decimal:
    total = ZERO
    for text in texts:
        total += parse_amount(text)
    return q(total)


@dataclass(frozen=True)
class Payable:
    eligible: Decimal
    deductible_applied: Decimal
    after_deductible: Decimal
    copay: Decimal
    payer_share: Decimal
    cap_applied: bool
    amount: Decimal


def _paise(name: str, value: Decimal) -> Decimal:
    """Policy and claim money must already be whole paise. Rejected, not rounded, like invoice amounts."""
    if value != q(value):
        raise ValueError(f"{name} needs at most 2 decimals: {value}")
    return value


def compute_payable(
    eligible: Decimal,
    deductible_remaining: Decimal,
    copay_pct: Decimal,
    cap: Decimal,
) -> Payable:
    """Order: deductible first, then co-pay on what remains, then the per-claim cap.

    The co-pay is the only value rounded here. Every other figure is already paise, so the cap is compared on paise.
    """
    if min(eligible, deductible_remaining, cap) < 0:
        raise ValueError("money inputs must not be negative")
    if not Decimal("0") <= copay_pct <= HUNDRED:
        raise ValueError("copay_pct must be between 0 and 100")
    eligible = _paise("eligible", eligible)
    deductible_remaining = _paise("deductible_remaining", deductible_remaining)
    cap = _paise("cap", cap)
    deductible_applied = min(deductible_remaining, eligible)
    after = eligible - deductible_applied
    copay = q(after * copay_pct / HUNDRED)  # the one rounding step in this function
    payer = after - copay
    return Payable(
        eligible=eligible,
        deductible_applied=deductible_applied,
        after_deductible=after,
        copay=copay,
        payer_share=payer,
        cap_applied=payer > cap,
        amount=min(payer, cap),
    )


def as_json(pay: Payable) -> dict[str, Any]:
    body = asdict(pay)
    return {key: (money_str(val) if isinstance(val, Decimal) else val) for key, val in body.items()}
