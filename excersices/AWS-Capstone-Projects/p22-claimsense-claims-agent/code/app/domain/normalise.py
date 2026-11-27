"""Normalise what the document intake reads: Indian dates, 12-hour times and rupee amounts. Pure Python, no LLM.

The site's PDFs use 21/10/2026, 6:40 PM and Rs. 22,500. These functions turn them into YYYY-MM-DD, HH:MM and Decimal.
"""

import re
from datetime import date
from decimal import Decimal, InvalidOperation

from app.domain.money import to_cents

_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_TIME_12H = re.compile(r"^(\d{1,2}):(\d{2})\s*(AM|PM)$", re.IGNORECASE)


def to_iso_date(text: str) -> str:
    """'21/10/2026' -> '2026-10-21' (day first). ISO input passes through. Anything else raises ValueError."""
    value = text.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return date.fromisoformat(value).isoformat()
    match = _DMY.match(value)
    if not match:
        raise ValueError(f"unrecognised date: {text!r}")
    day, month, year = (int(part) for part in match.groups())
    return date(year, month, day).isoformat()  # raises ValueError for 31/02/2026


def to_24h(text: str) -> str:
    """'6:40 PM' -> '18:40', '12:05 AM' -> '00:05', '12:30 PM' -> '12:30'. 24-hour input passes through."""
    value = text.strip()
    match = _TIME_12H.match(value)
    if not match:
        if re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", value):
            return value
        raise ValueError(f"unrecognised time: {text!r}")
    hour, minute, meridiem = int(match[1]), int(match[2]), match[3].upper()
    if not 1 <= hour <= 12 or minute > 59:
        raise ValueError(f"time out of range: {text!r}")
    hour = hour % 12 + (12 if meridiem == "PM" else 0)  # 12 AM -> 0, 12 PM -> 12
    return f"{hour:02d}:{minute:02d}"


def to_rupees(text: str) -> Decimal:
    """'Rs. 22,500' -> Decimal('22500.00'). Indian grouping (2,13,000) is fine too. Non-numeric input raises."""
    cleaned = text.strip().removeprefix("Rs.").removeprefix("Rs").replace(",", "").strip()
    try:
        value = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"unrecognised amount: {text!r}") from exc
    if not value.is_finite():
        raise ValueError(f"unrecognised amount: {text!r}")
    return to_cents(value)
