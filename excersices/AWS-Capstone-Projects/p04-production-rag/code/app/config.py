"""Environment-driven settings. Reads variable values at call time; never prints them."""

import os
from decimal import Decimal, InvalidOperation
from pathlib import Path

from app.cost import Pricing

DEFAULT_EMBED_DIM = 768


def embed_dim() -> int:
    return int((os.getenv("RAG_EMBED_DIM") or str(DEFAULT_EMBED_DIM)).strip())


def embed_model_name() -> str:
    """The name stored with every vector, so a model change is visible in the data (ADR-001)."""
    raw = (os.getenv("EMBED_MODEL") or "").strip()
    if not raw:
        raise ValueError("EMBED_MODEL is not set; see code/.env.example")
    return raw


def blob_root() -> Path:
    raw = (os.getenv("RAG_BLOB_DIR") or "").strip()
    return Path(raw) if raw else Path(__file__).resolve().parents[1] / "data" / "blobs"


def database_url() -> str:
    raw = (os.getenv("RAG_DATABASE_URL") or "").strip()
    if not raw:
        raise ValueError("RAG_DATABASE_URL is not set; copy code/.env.example to .env and fill it in")
    return raw


def _decimal_env(name: str) -> Decimal:
    raw = (os.getenv(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is not set; see code/.env.example")
    try:
        return Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError(f"{name} must be a decimal number") from exc


def load_pricing() -> Pricing:
    return Pricing(
        input_per_mtok=_decimal_env("RAG_PRICE_INPUT_PER_MTOK"),
        output_per_mtok=_decimal_env("RAG_PRICE_OUTPUT_PER_MTOK"),
    )
