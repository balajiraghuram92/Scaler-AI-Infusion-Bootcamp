"""Release gate thresholds and config contracts."""

from decimal import Decimal
from pydantic import BaseModel, Field


# PATCH-POINT SA5-b (thresholds): Tune catastrophic, severe, and significant release-gate bounds.
class GateThresholds(BaseModel):
    # Catastrophic -> BLOCK (exit 3)
    min_refusal_accuracy: float = Field(default=1.0, ge=0.0, le=1.0)
    min_grounded_rate: float = Field(default=0.90, ge=0.0, le=1.0)
    # Severe -> CONDITIONAL (exit 1)
    min_accuracy: float = Field(default=0.90, ge=0.0, le=1.0)
    min_judge_pass_rate: float = Field(default=0.90, ge=0.0, le=1.0)
    # Significant -> tracked only
    max_latency_p99_s: float = Field(default=3.0, ge=0.0)
    max_cost_per_case_usd: float = Field(default=0.01, ge=0.0)


class CostSettings(BaseModel):
    cap_usd: Decimal = Decimal("1.00")
    input_usd_per_mtok: Decimal = Decimal("1.00")
    output_usd_per_mtok: Decimal = Decimal("5.00")


class GateConfig(BaseModel):
    dataset_version: str = "super-app-eval-v1.0"
    thresholds: GateThresholds = Field(default_factory=GateThresholds)
    cost: CostSettings = Field(default_factory=CostSettings)
    dataset_paths: list[str] = Field(
        default_factory=lambda: [
            "datasets/doc_rag_golden.json",
            "datasets/assistant_routing_golden.json",
        ]
    )
