"""Settings from environment variables. Bad values raise ValueError at start-up, not halfway through a run."""
import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

from app.budget import Budget

load_dotenv(override=True)

DEFAULT_TRUST_CONFIG = Path(__file__).resolve().parent.parent / "config" / "domain_tiers.json"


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
        max_searches=_int_env("DILIGENCE_MAX_SEARCHES", 5),
        max_pages=_int_env("DILIGENCE_MAX_PAGES", 12),
        timeout_s=_float_env("DILIGENCE_TIMEOUT_S", 90.0),
    )


def max_age_days_from_env() -> int:
    return _int_env("DILIGENCE_MAX_AGE_DAYS", 365)


def as_of_from_env() -> date:
    raw = _raw("DILIGENCE_AS_OF")
    if not raw:
        return date.today()
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(f"DILIGENCE_AS_OF must be YYYY-MM-DD, got {raw!r}") from exc


def trust_config_path_from_env() -> Path:
    raw = _raw("DILIGENCE_TRUST_CONFIG")
    return Path(raw) if raw else DEFAULT_TRUST_CONFIG
