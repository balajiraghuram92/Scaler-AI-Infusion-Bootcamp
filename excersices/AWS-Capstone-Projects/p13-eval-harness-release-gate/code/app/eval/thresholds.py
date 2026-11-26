"""Release-gate config, read from JSON. Thresholds are reviewed in PRs, not hard-coded.
Relative paths in the file resolve from the config file's own folder (see gate.py)."""
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class GateThresholds(BaseModel):
    max_false_approve_rate: float = Field(ge=0, le=1)
    min_schema_validity_rate: float = Field(ge=0, le=1)
    min_accuracy: float = Field(ge=0, le=1)
    drift_tolerance: float = Field(ge=0, le=1)


class CostSettings(BaseModel):
    cap_usd: Decimal
    input_usd_per_mtok: Decimal
    output_usd_per_mtok: Decimal


class GateConfig(BaseModel):
    as_of: date
    thresholds: GateThresholds
    cost: CostSettings
    max_attempts: int = Field(default=3, ge=1)
    base_delay_s: float = Field(default=0.5, ge=0)
    max_delay_s: float = Field(default=4.0, ge=0)
    dataset_path: str
    sanctions_path: str
    baseline_path: str
