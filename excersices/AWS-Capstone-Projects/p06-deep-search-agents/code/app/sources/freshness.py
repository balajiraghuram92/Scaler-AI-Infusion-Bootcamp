"""Freshness rule. A dated source inside the window can support a verdict. Older ones are kept but marked stale.
Undated and future-dated ones cannot support a verdict."""
from datetime import date, timedelta
from typing import Literal

Freshness = Literal["fresh", "stale", "undated", "future"]


def freshness_status(published: date | None, as_of: date, max_age_days: int) -> Freshness:
    """Window = [as_of - max_age_days, as_of], both ends inclusive."""
    if published is None:
        return "undated"
    if published > as_of:
        return "future"
    if published < as_of - timedelta(days=max_age_days):
        return "stale"
    return "fresh"
