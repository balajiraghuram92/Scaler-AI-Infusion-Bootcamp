"""Paths, the Prices model and cost maths. Prices in config/prices.json are decided reference defaults (28 Nov)."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

CODE_DIR = Path(__file__).resolve().parent.parent
PRICES_PATH = CODE_DIR / "config" / "prices.json"
FIXTURE_PATH = CODE_DIR / "tests" / "fixtures" / "earnings_week.json"

_SIX_PLACES = Decimal("0.000001")
_THOUSAND = Decimal(1000)


class Prices(BaseModel):
    label: str
    currency: str
    input_per_1k: Decimal = Field(ge=0)
    output_per_1k: Decimal = Field(ge=0)


def load_prices(path: Path = PRICES_PATH) -> Prices:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"price config not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"price config is not valid JSON: {path}") from exc
    try:
        return Prices.model_validate(raw)
    except ValidationError as exc:
        raise ValueError(f"price config is invalid: {exc}") from exc


def estimate_cost(input_tokens: int, output_tokens: int, prices: Prices) -> Decimal:
    """Plain Decimal maths: each side is priced per 1K tokens and the two are added."""
    input_cost = Decimal(input_tokens) / _THOUSAND * prices.input_per_1k
    output_cost = Decimal(output_tokens) / _THOUSAND * prices.output_per_1k
    return (input_cost + output_cost).quantize(_SIX_PLACES)
