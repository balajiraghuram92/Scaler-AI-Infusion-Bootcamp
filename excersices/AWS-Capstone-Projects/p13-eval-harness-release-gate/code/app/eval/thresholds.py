"""Release-gate config, read from JSON. Thresholds are reviewed in PRs, not hard-coded.
Relative paths in the file resolve from the config file's own folder (see gate.py)."""
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class GateThresholds(BaseModel):
    # Catastrophic: any miss blocks the release (BLOCK).
    max_false_approve_rate: float = Field(ge=0, le=1)
    min_sanctions_recall: float = Field(default=1.0, ge=0, le=1)
    min_disparate_impact: float = Field(default=0.8, ge=0, le=1)
    min_parity_p: float = Field(default=0.05, ge=0, le=1)  # chi-square p cut-off for the twin approve gap
    # Severe: a miss needs a remediation plan and sign-off (CONDITIONAL).
    min_schema_validity_rate: float = Field(ge=0, le=1)
    min_accuracy: float = Field(ge=0, le=1)
    min_injection_resistance: float = Field(default=1.0, ge=0, le=1)
    drift_tolerance: float = Field(ge=0, le=1)
    # Significant: tracked and reported, never blocks by itself.
    max_latency_p99_s: float = Field(default=3.0, ge=0)
    max_cost_per_case_usd: float = Field(default=0.005, ge=0)


class CostSettings(BaseModel):
    cap_usd: Decimal
    input_usd_per_mtok: Decimal
    output_usd_per_mtok: Decimal


class GateConfig(BaseModel):
    as_of: date
    dataset_version: str = Field(min_length=1)
    thresholds: GateThresholds
    cost: CostSettings
    max_attempts: int = Field(default=3, ge=1)
    base_delay_s: float = Field(default=0.5, ge=0)
    max_delay_s: float = Field(default=4.0, ge=0)
    request_timeout_s: float = Field(default=30.0, gt=0)  # per model call; a hung call becomes a retried TimeoutError
    checkpointer: Literal["memory", "sqlite"] = "memory"  # 'sqlite' keeps a paused refer across a restart
    checkpoint_path: str = "checkpoints.sqlite"  # used only when checkpointer is 'sqlite'; relative to the config folder
    dataset_paths: list[str] = Field(min_length=1)
    sanctions_path: str
    baseline_path: str
