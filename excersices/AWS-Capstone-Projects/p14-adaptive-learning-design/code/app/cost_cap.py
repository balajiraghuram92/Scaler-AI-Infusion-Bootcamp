"""Daily LLM spend cap. Reserve the worst case before a call, settle to the actual cost after it.

Money is integer paise. Maths uses Decimal and rounds up. Nothing here comes from LLM output.
"""

import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import ROUND_CEILING, Decimal

from sqlalchemy.orm import Session, sessionmaker

from app.models import LlmSpendDaily


class DailyCapExceeded(RuntimeError):
    """Raised before an LLM call when the day's cap would be passed (fail closed)."""


@dataclass(frozen=True)
class Pricing:
    input_paise_per_1k: Decimal
    output_paise_per_1k: Decimal


@dataclass(frozen=True)
class Reservation:
    day: date
    paise: int


def estimate_tokens(text: str) -> int:
    """Rough fallback (about 4 characters per token) when the provider reports no usage."""
    return max(1, len(text) // 4)


def cost_paise(input_tokens: int, output_tokens: int, pricing: Pricing) -> int:
    total = (
        Decimal(input_tokens) * pricing.input_paise_per_1k
        + Decimal(output_tokens) * pricing.output_paise_per_1k
    ) / Decimal(1000)
    return int(total.to_integral_value(rounding=ROUND_CEILING))


def _row_for_day(session: Session, day: date) -> LlmSpendDaily:
    row = session.get(LlmSpendDaily, day, with_for_update=True)
    if row is None:
        row = LlmSpendDaily(spend_date=day, spent_paise=0, reserved_paise=0)
        session.add(row)
        session.flush()
    return row


class DailyCostCap:
    def __init__(
        self,
        session_factory: sessionmaker,
        cap_paise: int,
        today: Callable[[], date] | None = None,
    ) -> None:
        if cap_paise <= 0:
            raise ValueError("daily_cap_paise must be positive")
        self._sf = session_factory
        self._cap = cap_paise
        self._today = today or (lambda: datetime.now(timezone.utc).date())
        self._lock = threading.Lock()  # one process; the row lock covers several processes on PostgreSQL (untested)

    def reserve(self, estimate_paise: int) -> Reservation:
        day = self._today()
        with self._lock, self._sf() as session, session.begin():
            row = _row_for_day(session, day)
            if row.spent_paise + row.reserved_paise + estimate_paise > self._cap:
                raise DailyCapExceeded(f"daily LLM cap of {self._cap} paise would be exceeded")
            row.reserved_paise += estimate_paise
        return Reservation(day=day, paise=estimate_paise)

    def settle(self, reservation: Reservation, actual_paise: int) -> None:
        with self._lock, self._sf() as session, session.begin():
            row = _row_for_day(session, reservation.day)
            row.reserved_paise = max(0, row.reserved_paise - reservation.paise)
            row.spent_paise += actual_paise

    def totals(self) -> tuple[int, int]:
        """Return (spent, reserved) for today."""
        with self._sf() as session:
            row = session.get(LlmSpendDaily, self._today())
            return (row.spent_paise, row.reserved_paise) if row else (0, 0)
