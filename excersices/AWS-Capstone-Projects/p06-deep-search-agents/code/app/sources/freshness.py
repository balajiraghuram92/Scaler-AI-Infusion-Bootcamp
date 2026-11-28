"""Freshness by field. Each check key has a half-life in days (config/fields.json). A dated claim is 'fresh' while it is no
older than two half-lives, and its score halves every half-life. Undated and future-dated claims cannot support a verdict (ADR-005)."""
import json
from datetime import date
from pathlib import Path
from typing import Literal

Freshness = Literal["fresh", "stale", "undated", "future"]
WINDOW_HALF_LIVES = 2  # a claim older than this many half-lives is stale


def load_half_lives(path: Path) -> tuple[dict[str, int], int]:
    """Read the per-key half-lives and the default. A value that is not a positive whole number raises ValueError."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    default = int(raw.get("default_half_life_days", 365))
    table: dict[str, int] = {}
    for key, days in raw.get("half_life_days", {}).items():
        if not isinstance(days, int) or days < 1:
            raise ValueError(f"half-life for {key} must be a positive whole number of days")
        table[key] = days
    if default < 1:
        raise ValueError("default_half_life_days must be a positive whole number")
    return table, default


def freshness_status(published: date | None, as_of: date, half_life_days: int) -> Freshness:
    """Window = two half-lives, both ends inclusive. Future and undated are reported separately."""
    if published is None:
        return "undated"
    if published > as_of:
        return "future"
    age = (as_of - published).days
    return "fresh" if age <= WINDOW_HALF_LIVES * half_life_days else "stale"


def freshness_score(age_days: int, half_life_days: int) -> float:
    """0.5 ** (age / half-life): 1.0 today, 0.5 after one half-life. Rounded for the report."""
    return round(0.5 ** (max(age_days, 0) / half_life_days), 3)


def claim_freshness(published: date | None, as_of: date, half_life_days: int) -> tuple[Freshness, float]:
    status = freshness_status(published, as_of, half_life_days)
    if status in ("undated", "future") or published is None:
        return status, 0.0
    return status, freshness_score((as_of - published).days, half_life_days)
