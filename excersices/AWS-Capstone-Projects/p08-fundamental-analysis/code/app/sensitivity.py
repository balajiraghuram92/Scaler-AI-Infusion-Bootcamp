"""Sensitivity table for the DCF choices the site does not give (28 Nov; DESIGN open question 9).

Each row changes one constant in app/dcf.py, reruns the base case on the same company, and reports whether the
inputs moved. The constant is patched only while its row runs, and the patch is undone after it.
"""

from dataclasses import dataclass
from decimal import Decimal
from unittest.mock import patch

from app import dcf
from app.schemas import CompanyFinancials

# constant name -> values to try (the stated default is in the middle or first, as the table shows)
GRID: dict[str, tuple[str, ...]] = {
    "GROWTH_CAP": ("0.10", "0.12", "0.15"),
    "GROWTH_FLOOR": ("0.04", "0.06", "0.08"),
    "CAGR_GAP": ("0.02", "0.03", "0.05"),
    "SHRINKING_GROWTH": ("0.02", "0.03", "0.04"),
    "LEVERAGE_TRIGGER": ("2.0", "3.0", "4.0"),
    "RAISED_DISCOUNT": ("0.10", "0.11", "0.12"),
}


@dataclass(frozen=True)
class SensRow:
    constant: str
    value: Decimal
    growth: Decimal
    discount: Decimal
    per_share: Decimal  # base case, USD per share
    change_usd: Decimal  # against the stated default, USD per share
    change_pct: Decimal | None  # in percent; None when the stated default is zero or negative (a percent is then misleading)
    moved: bool  # True when growth or discount differs from the stated default


def sensitivity_rows(f: CompanyFinancials) -> list[SensRow]:
    baseline = dcf.choose_inputs(f)
    base_value = dcf.scenarios(f)["base"].per_share
    rows: list[SensRow] = []
    for constant, values in GRID.items():
        for text in values:
            with patch.object(dcf, constant, Decimal(text)):
                inputs = dcf.choose_inputs(f)
                per_share = dcf.scenarios(f)["base"].per_share
            rows.append(
                SensRow(
                    constant=constant,
                    value=Decimal(text),
                    growth=inputs.growth,
                    discount=inputs.discount,
                    per_share=per_share,
                    change_usd=per_share - base_value,
                    change_pct=(per_share / base_value - 1) * 100 if base_value > 0 else None,
                    moved=(inputs.growth, inputs.discount) != (baseline.growth, baseline.discount),
                )
            )
    return rows
