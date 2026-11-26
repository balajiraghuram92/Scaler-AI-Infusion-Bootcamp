"""Settings loaded from environment variables. Missing required values fail at startup."""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from dotenv import load_dotenv

REQUIRED = ("DATABASE_URL", "LLM_PROVIDER", "LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL")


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

    def __post_init__(self) -> None:
        if self.max_output_tokens <= 0:
            raise ValueError("MAX_OUTPUT_TOKENS must be positive")
        if self.daily_cap_paise <= 0:
            raise ValueError("DAILY_LLM_CAP_PAISE must be positive")
        if self.input_paise_per_1k < 0 or self.output_paise_per_1k < 0:
            raise ValueError("token prices must not be negative")
        for name in ("content_ttl_seconds", "pointer_ttl_seconds", "outcome_ttl_seconds"):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} must be positive")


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
    )
