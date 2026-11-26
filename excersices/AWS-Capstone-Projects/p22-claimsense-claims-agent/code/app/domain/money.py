"""Payable calculation in plain Decimal. The LLM never touches these numbers."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
HUNDRED = Decimal("100")
ZERO = Decimal("0.00")


def to_cents(value: Decimal) -> Decimal:
    """Round to 2 decimal places, half up (the usual insurer rule)."""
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
        """Strings keep the audit trail and the graph state JSON-safe."""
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
    """Order: depreciate parts, add labour, take deductible, take co-pay, apply sum insured cap."""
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
