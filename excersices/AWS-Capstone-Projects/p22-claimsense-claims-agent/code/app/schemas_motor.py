"""Motor facts read from claim documents. The readers (an LLM over the PDF in production, a fake in tests) fill these fields.

Money is Decimal here and becomes a string again when it goes into graph state (JSON-safe).
"""

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SurveyLine(BaseModel):
    """One line of the surveyor's assessment table. Category picks the depreciation rate (DEP-1)."""

    model_config = ConfigDict(extra="forbid")

    description: str = Field(min_length=1, max_length=80)
    category: Literal["metal", "plastic_rubber", "fibre_glass", "glass", "labour"]
    amount: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class MotorFacts(BaseModel):
    """Everything the motor path needs from the documents. Fields come from the claim form, survey and FIR."""

    model_config = ConfigDict(extra="forbid")

    claimant_name: str = Field(min_length=1, max_length=80)     # claim form
    claim_reg: str = Field(min_length=1, max_length=20)         # claim form
    loss_date: date                                             # claim form
    loss_time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")  # claim form, 24-hour HH:MM
    intimation_date: date                                       # claim form
    licence_valid_till: date                                    # claim form
    fir_filed: bool                                             # claim form
    witness_available: bool                                     # claim form
    own_damage_claimed: bool = True                             # claim form
    garage_id: str = Field(min_length=1, max_length=10)         # claim form
    garage_estimate: Decimal = Field(ge=0, max_digits=12, decimal_places=2)  # claim form
    survey_lines: list[SurveyLine] = Field(min_length=1, max_length=40)      # survey
    surveyor_cause_consistent: bool                             # survey
    inconsistency: Literal["low", "medium", "high"] = "low"     # survey vs claim form (LLM severity)
    fir_date: date | None = None                                # FIR, None when no FIR
