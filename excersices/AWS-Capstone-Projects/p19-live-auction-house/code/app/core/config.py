"""Settings from environment variables. Required values fail fast with ValueError."""

from __future__ import annotations

from collections.abc import Mapping

from pydantic import BaseModel, Field

DEFAULT_CURRENCY = "INR"
DEFAULT_INCREMENT_MINOR = 100


class Settings(BaseModel):
    database_url: str
    currency: str = DEFAULT_CURRENCY
    min_bid_increment_minor: int = Field(default=DEFAULT_INCREMENT_MINOR, gt=0)
    rabbitmq_url: str | None = None
    redis_url: str | None = None
    payment_api_key: str | None = None
    payment_webhook_secret: str | None = None  # HMAC secret the provider signs webhooks with


def load_settings(env: Mapping[str, str]) -> Settings:
    database_url = env.get("DATABASE_URL", "").strip()
    if not database_url:
        raise ValueError("DATABASE_URL is not set")

    raw_increment = env.get("MIN_BID_INCREMENT_MINOR", "").strip()
    try:
        increment = int(raw_increment) if raw_increment else DEFAULT_INCREMENT_MINOR
    except ValueError as exc:
        raise ValueError("MIN_BID_INCREMENT_MINOR must be an integer") from exc

    return Settings(
        database_url=database_url,
        currency=env.get("CURRENCY", "").strip() or DEFAULT_CURRENCY,
        min_bid_increment_minor=increment,
        rabbitmq_url=env.get("RABBITMQ_URL") or None,
        redis_url=env.get("REDIS_URL") or None,
        payment_api_key=env.get("PAYMENT_API_KEY") or None,
        payment_webhook_secret=env.get("PAYMENT_WEBHOOK_SECRET") or None,
    )
