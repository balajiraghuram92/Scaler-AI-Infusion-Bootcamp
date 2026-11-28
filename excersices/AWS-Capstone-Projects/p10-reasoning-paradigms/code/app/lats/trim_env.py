"""Mock trading environment for LATS. Toy formulas on purpose, so every number can be checked by hand (site 6.8). Illustrative, not a trading system."""

import copy
from decimal import ROUND_HALF_UP, Decimal

from pydantic import BaseModel, Field

ONE_PLACE = Decimal("0.1")
EXPOSURE_PER_POINT = Decimal("0.4")  # toy model: one point of trim on one name moves exposure by 0.4 points
SLIPPAGE_BASE = Decimal(5)
SLIPPAGE_PER_NAME = Decimal(2)
SLIPPAGE_PER_PERCENT = Decimal("1.5")


class TrimState(BaseModel):
    tech_exposure_pct: Decimal
    target_pct: Decimal
    slippage_bps: list[Decimal] = Field(default_factory=list)


def initial_state() -> TrimState:
    """Tech is 40 percent of the book; the target is 30 percent (site 6.8)."""
    return TrimState(tech_exposure_pct=Decimal("40.0"), target_pct=Decimal("30.0"))


def apply_trim(state: TrimState, positions: list[str], pct: Decimal) -> tuple[TrimState, str]:
    """Return (new state, observation). The parent state is never changed: every branch gets a copy."""
    new = copy.deepcopy(state)
    names = len(positions)
    impact = (SLIPPAGE_BASE + names * SLIPPAGE_PER_NAME + pct * SLIPPAGE_PER_PERCENT).quantize(ONE_PLACE, ROUND_HALF_UP)
    new.slippage_bps.append(impact)
    new.tech_exposure_pct = (state.tech_exposure_pct - pct * names * EXPOSURE_PER_POINT).quantize(
        ONE_PLACE, ROUND_HALF_UP
    )
    observation = (
        f"Trimmed {positions} by {pct}% each. Slippage {impact} bps. "
        f"New tech exposure: {new.tech_exposure_pct}%."
    )
    return new, observation


def reached_target(state: TrimState) -> bool:
    return state.tech_exposure_pct <= state.target_pct
