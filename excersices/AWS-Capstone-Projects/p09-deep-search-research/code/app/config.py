"""Settings from environment variables. Bad values raise ValueError at start-up, not halfway through a run."""
import os
from datetime import date

from dotenv import load_dotenv

from app.budget import Budget

load_dotenv(override=True)


def _raw(name: str) -> str:
    return (os.getenv(name) or "").strip()


def _int_env(name: str, default: int) -> int:
    raw = _raw(name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a whole number, got {raw!r}") from exc


def _float_env(name: str, default: float) -> float:
    raw = _raw(name)
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number, got {raw!r}") from exc


def budget_from_env() -> Budget:
    return Budget(
        max_searches=_int_env("RESEARCH_MAX_SEARCHES", 5),
        max_pages=_int_env("RESEARCH_MAX_PAGES", 20),
        timeout_s=_float_env("RESEARCH_TIMEOUT_S", 90.0),
    )


def max_age_days_from_env() -> int:
    return _int_env("RESEARCH_MAX_AGE_DAYS", 180)


def as_of_from_env() -> date:
    raw = _raw("RESEARCH_AS_OF")
    if not raw:
        return date.today()
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(f"RESEARCH_AS_OF must be YYYY-MM-DD, got {raw!r}") from exc
