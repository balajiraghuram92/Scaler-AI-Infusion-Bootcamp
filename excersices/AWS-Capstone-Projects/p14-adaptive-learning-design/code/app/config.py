"""Settings loaded from environment variables. Missing required values fail at startup.

Secrets (API keys) are read by core/llminfo.py and never stored here, so repr(Settings) is safe to log.
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from dotenv import load_dotenv

REQUIRED = ("DATABASE_URL", "LLM_PROVIDER", "LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL")

# Field name -> environment variable, for every setting that must be greater than zero.
POSITIVE_SETTINGS = {
    "max_output_tokens": "MAX_OUTPUT_TOKENS",
    "daily_cap_paise": "DAILY_LLM_CAP_PAISE",
    "content_ttl_seconds": "CONTENT_TTL_SECONDS",
    "pointer_ttl_seconds": "POINTER_TTL_SECONDS",
    "outcome_ttl_seconds": "OUTCOME_TTL_SECONDS",
    "retry_attempts": "RETRY_ATTEMPTS",
    "breaker_window_seconds": "BREAKER_WINDOW_SECONDS",
    "breaker_min_calls": "BREAKER_MIN_CALLS",
    "breaker_cooldown_seconds": "BREAKER_COOLDOWN_SECONDS",
    "llm_call_timeout_seconds": "LLM_CALL_TIMEOUT_SECONDS",
    "job_batch_size": "JOB_BATCH_SIZE",
    "sync_generation_max": "SYNC_GENERATION_MAX",
    "playlist_min_items": "PLAYLIST_MIN_ITEMS",
    "playlist_max_items": "PLAYLIST_MAX_ITEMS",
    "playlist_ttl_seconds": "PLAYLIST_TTL_SECONDS",
}


@dataclass(frozen=True)
class Settings:
    database_url: str
    llm_model: str
    max_output_tokens: int = 600
    input_paise_per_1k: Decimal = Decimal("9")
    output_paise_per_1k: Decimal = Decimal("44")
    daily_cap_paise: int = 50_000
    content_ttl_seconds: float = 3600.0
    pointer_ttl_seconds: float = 300.0
    outcome_ttl_seconds: float = 30.0
    reviewer_ids: frozenset[str] = frozenset()
    small_model: str = ""  # LLM_SMALL_MODEL: same provider, cheaper model for simple tasks
    backup_provider: str = ""  # LLM_BACKUP_PROVIDER set means a backup provider is configured
    retry_attempts: int = 3
    retry_base_seconds: float = 0.5
    breaker_failure_rate: float = 0.20  # open at 20% failures (the site's rule), checked over the window below
    breaker_window_seconds: float = 60.0
    breaker_min_calls: int = 5  # no rate is judged on fewer calls than this
    breaker_cooldown_seconds: float = 30.0
    llm_call_timeout_seconds: float = 30.0  # one provider call; a call past this counts as a transient failure
    job_batch_size: int = 10
    sync_generation_max: int = 5
    playlist_refill_below: int = 5
    playlist_min_items: int = 20
    playlist_max_items: int = 30
    playlist_ttl_seconds: float = 86_400.0

    def __post_init__(self) -> None:
        # Error messages name the environment variable, because that is what the operator edits.
        for field, env_name in POSITIVE_SETTINGS.items():
            if getattr(self, field) <= 0:
                raise ValueError(f"{env_name} must be positive")
        if self.input_paise_per_1k < 0 or self.output_paise_per_1k < 0:
            raise ValueError("PRICE_*_PAISE_PER_1K must not be negative")
        if self.playlist_min_items > self.playlist_max_items:
            raise ValueError("PLAYLIST_MIN_ITEMS must not exceed PLAYLIST_MAX_ITEMS")


def _get(env: Mapping[str, str], name: str) -> str:
    return (env.get(name) or "").strip()


def _int(env: Mapping[str, str], name: str, default: int) -> int:
    raw = _get(env, name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc


def _float(env: Mapping[str, str], name: str, default: float) -> float:
    raw = _get(env, name)
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number, got {raw!r}") from exc


def _dec(env: Mapping[str, str], name: str, default: str) -> Decimal:
    raw = _get(env, name) or default
    try:
        return Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError(f"{name} must be a number, got {raw!r}") from exc


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Read settings. Pass a mapping in tests; leave it None to read the environment and .env."""
    if env is None:
        load_dotenv()
        env = os.environ
    missing = [name for name in REQUIRED if not _get(env, name)]
    if missing:
        raise ValueError(
            f"Missing required settings: {', '.join(missing)}. Copy .env.example to .env and fill them in."
        )
    reviewers = frozenset(x.strip() for x in _get(env, "REVIEWER_IDS").split(",") if x.strip())
    return Settings(
        database_url=_get(env, "DATABASE_URL"),
        llm_model=_get(env, "LLM_MODEL"),
        max_output_tokens=_int(env, "MAX_OUTPUT_TOKENS", 600),
        input_paise_per_1k=_dec(env, "PRICE_INPUT_PAISE_PER_1K", "9"),
        output_paise_per_1k=_dec(env, "PRICE_OUTPUT_PAISE_PER_1K", "44"),
        daily_cap_paise=_int(env, "DAILY_LLM_CAP_PAISE", 50_000),
        reviewer_ids=reviewers,
        small_model=_get(env, "LLM_SMALL_MODEL"),
        backup_provider=_get(env, "LLM_BACKUP_PROVIDER"),
        retry_attempts=_int(env, "RETRY_ATTEMPTS", 3),
        retry_base_seconds=_float(env, "RETRY_BASE_SECONDS", 0.5),
        breaker_failure_rate=_float(env, "BREAKER_FAILURE_RATE", 0.20),
        breaker_window_seconds=_float(env, "BREAKER_WINDOW_SECONDS", 60.0),
        breaker_min_calls=_int(env, "BREAKER_MIN_CALLS", 5),
        breaker_cooldown_seconds=_float(env, "BREAKER_COOLDOWN_SECONDS", 30.0),
        llm_call_timeout_seconds=_float(env, "LLM_CALL_TIMEOUT_SECONDS", 30.0),
        job_batch_size=_int(env, "JOB_BATCH_SIZE", 10),
        sync_generation_max=_int(env, "SYNC_GENERATION_MAX", 5),
        playlist_refill_below=_int(env, "PLAYLIST_REFILL_BELOW", 5),
        playlist_min_items=_int(env, "PLAYLIST_MIN_ITEMS", 20),
        playlist_max_items=_int(env, "PLAYLIST_MAX_ITEMS", 30),
        playlist_ttl_seconds=_float(env, "PLAYLIST_TTL_SECONDS", 86_400.0),
    )
