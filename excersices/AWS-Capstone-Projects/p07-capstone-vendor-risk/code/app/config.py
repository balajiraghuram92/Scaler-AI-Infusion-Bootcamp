"""Settings from environment variables. Missing or bad values raise ValueError at start-up, not halfway through a review.

Names only live here. Values live in the repo-root .env, which is never committed (see code/.env.example).
"""

import os
from datetime import date

from dotenv import load_dotenv

from app.research.catalog import load_trusted_domains
from app.schemas import Budget

load_dotenv()

DEFAULT_BUDGET = Budget(max_searches=4, max_pages=8, timeout_s=60.0)
DEFAULT_AS_OF = date(2026, 11, 26)  # fixed on purpose: the same as-of date gives the same review
RUN_MODES = ("offline", "live")
LIVE_MODEL_VARS = ("AZURE_HAIKU_ENDPOINT", "AZURE_API_KEY", "AZURE_HAIKU_MODEL_NAME")
# One source of truth: Agent C's research/trusted_domains.json. Config re-exports it; it does not keep a second copy.
TRUSTED_DOMAINS: frozenset[str] = load_trusted_domains()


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
    """Hard limits for one review. Budget validation rejects zero or negative values with ValueError."""
    return Budget(
        max_searches=_int_env("VENDOR_MAX_SEARCHES", DEFAULT_BUDGET.max_searches),
        max_pages=_int_env("VENDOR_MAX_PAGES", DEFAULT_BUDGET.max_pages),
        timeout_s=_float_env("VENDOR_TIMEOUT_S", DEFAULT_BUDGET.timeout_s),
    )


def as_of_from_env() -> date:
    """The fixed as-of date for every check window. Set VENDOR_AS_OF=YYYY-MM-DD to change it."""
    raw = _raw("VENDOR_AS_OF")
    if not raw:
        return DEFAULT_AS_OF
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(f"VENDOR_AS_OF must be YYYY-MM-DD, got {raw!r}") from exc


def reviewer_ids() -> frozenset[str]:
    """User ids allowed to decide a review. Case is kept: these are the strings the X-User-Id header carries."""
    return frozenset(item.strip() for item in _raw("VENDOR_REVIEWER_IDS").split(",") if item.strip())


def policy_owner_from_env() -> str:
    """The user id that owns the policy library, or "" for no library (27 Nov). Every policy search filters on it."""
    return _raw("VENDOR_POLICY_OWNER")


def run_mode() -> str:
    mode = _raw("VENDOR_RISK_MODE") or "offline"
    if mode not in RUN_MODES:
        raise ValueError(f"VENDOR_RISK_MODE must be one of {', '.join(RUN_MODES)}, got {mode!r}")
    return mode


def require_live_model() -> None:
    """Live mode needs the model settings. The error names the missing variables, never their values."""
    missing = [name for name in LIVE_MODEL_VARS if not _raw(name)]
    if missing:
        raise ValueError("live mode needs these variables in .env: " + ", ".join(missing))
