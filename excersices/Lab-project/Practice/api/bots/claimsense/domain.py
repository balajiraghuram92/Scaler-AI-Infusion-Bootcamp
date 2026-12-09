"""Deterministic Decimal payable maths, fraud rules, coverage schema, and decision hash."""

import hashlib
import json
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

POLICY_PATH = Path(__file__).resolve().parent / "data" / "policy.json"

CENT = Decimal("0.01")
HUNDRED = Decimal("100")
ZERO = Decimal("0.00")

AUTO_APPROVE = "auto_approve"
REJECT = "reject"
REVIEW = "review"


class CoverageVerdict(BaseModel):
    verdict: Literal["covered", "not_covered", "unclear"]
    clause_ids: list[str] = Field(default_factory=list)
    reason: str = ""


class CitationError(ValueError):
    pass


def load_policy_pack(path: Path = POLICY_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def to_cents(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class PolicyTerms:
    sum_insured: Decimal
    deductible: Decimal
    copay_percent: Decimal
    depreciation_per_year_percent: Decimal
    depreciation_cap_percent: Decimal


@dataclass(frozen=True)
class PayableBreakdown:
    depreciation_percent: Decimal
    depreciation: Decimal
    net_loss: Decimal
    after_deductible: Decimal
    copay: Decimal
    payable: Decimal

    def as_strings(self) -> dict[str, str]:
        return {
            "depreciation_percent": str(self.depreciation_percent),
            "depreciation": str(self.depreciation),
            "net_loss": str(self.net_loss),
            "after_deductible": str(self.after_deductible),
            "copay": str(self.copay),
            "payable": str(self.payable),
        }


def calculate_payable(
    *,
    parts_covered: Decimal,
    labour: Decimal,
    vehicle_age_years: int,
    terms: PolicyTerms,
) -> PayableBreakdown:
    dep_percent = min(
        terms.depreciation_per_year_percent * vehicle_age_years,
        terms.depreciation_cap_percent,
    )
    depreciation = to_cents(parts_covered * dep_percent / HUNDRED)
    net_loss = to_cents(parts_covered - depreciation + labour)
    after_deductible = max(to_cents(net_loss - terms.deductible), ZERO)
    copay = to_cents(after_deductible * terms.copay_percent / HUNDRED)
    payable = min(after_deductible - copay, terms.sum_insured)
    return PayableBreakdown(
        depreciation_percent=dep_percent,
        depreciation=depreciation,
        net_loss=net_loss,
        after_deductible=after_deductible,
        copay=copay,
        payable=to_cents(payable),
    )


def fraud_flags(
    *,
    policy_id: str,
    incident_date: date,
    policy_start: date,
    claimed_amount: Decimal,
    median: Decimal,
    new_policy_days: int,
    median_multiple: Decimal,
    prior_claims: list[dict[str, Any]],
    injection_detected: bool = False,
) -> list[str]:
    flags: list[str] = []
    if incident_date < policy_start:
        flags.append("incident_before_policy_start")
    elif 0 <= (incident_date - policy_start).days <= new_policy_days:
        flags.append("new_policy_claim")
    if claimed_amount > median * median_multiple:
        flags.append("amount_over_median_multiple")
    if any(
        prior.get("policy_id") == policy_id
        and prior.get("incident_date") == incident_date.isoformat()
        and Decimal(str(prior.get("claimed_amount", "0"))) == claimed_amount
        for prior in prior_claims
    ):
        flags.append("duplicate_claim")
    if injection_detected:
        flags.append("prompt_injection_detected")
    return flags


def choose_decision(
    *,
    verdict: str,
    payable: Decimal,
    fraud_list: list[str],
    auto_limit: Decimal,
) -> str:
    if verdict == "not_covered":
        return REJECT
    if verdict != "covered":
        return REVIEW
    if fraud_list or payable > auto_limit:
        return REVIEW
    return AUTO_APPROVE


def decision_hash(
    *,
    claim_id: str,
    decision: str,
    payable: str,
    fraud_list: list[str],
    clause_ids: list[str],
) -> str:
    body = {
        "claim_id": claim_id,
        "decision": decision,
        "payable": payable,
        "fraud_flags": sorted(fraud_list),
        "clause_ids": sorted(clause_ids),
    }
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
