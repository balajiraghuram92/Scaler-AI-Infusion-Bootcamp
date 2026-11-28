"""Per-question cost in Decimal (INR). The token counts are estimates until the live run records provider usage.
Prices are never hard-coded: they come from the environment, and a missing price raises ValueError."""

import os
from decimal import ROUND_HALF_UP, Decimal

from app.config import COST_CAP_INR
from app.schemas import Result

MILLION = Decimal(1_000_000)
PRICE_IN_NAME = "PRICE_INR_PER_MTOK_INPUT"
PRICE_OUT_NAME = "PRICE_INR_PER_MTOK_OUTPUT"


def cost_inr(input_tokens: int, output_tokens: int, price_in: Decimal, price_out: Decimal) -> Decimal:
    """Prices are INR per million tokens. Rounded to four places, half up."""
    if min(input_tokens, output_tokens) < 0 or min(price_in, price_out) < 0:
        raise ValueError("tokens and prices must not be negative")
    total = (Decimal(input_tokens) * price_in + Decimal(output_tokens) * price_out) / MILLION
    return total.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def result_cost_inr(result: Result, price_in: Decimal, price_out: Decimal) -> Decimal:
    return cost_inr(result.est_input_tokens, result.est_output_tokens, price_in, price_out)


def within_cap(cost: Decimal, cap: Decimal = COST_CAP_INR) -> bool:
    return cost <= cap


def price_from_env() -> tuple[Decimal, Decimal]:
    """Read both prices from the environment. Names are in .env.example. Fails fast if either is missing."""
    values: list[Decimal] = []
    for name in (PRICE_IN_NAME, PRICE_OUT_NAME):
        raw = (os.getenv(name) or "").strip()
        if not raw:
            raise ValueError(f"{name} is missing; set the INR price per million tokens in .env (see .env.example).")
        values.append(Decimal(raw))
    return values[0], values[1]
