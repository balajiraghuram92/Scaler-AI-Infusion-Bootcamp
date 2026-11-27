"""Line-by-line motor assessment in Decimal: depreciation per part category, zero dep, deductible, IDV cap, total loss.

Rules are the site's (ClaimSense problem page, section 2 and 5). The category rates and the metal age bands come in
through a table argument, so the code does not invent the DEP-1 wording. Tests use the site's CLM-1001 and CLM-1010
worked examples.
"""

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from app.domain.money import to_cents

TOTAL_LOSS_RATIO = Decimal("0.75")  # OD-3: gross above 75% of IDV is a constructive total loss


def age_in_months(registered: date, loss: date) -> int:
    """Whole months from first registration to the loss. The day of month must be reached to count the month."""
    months = (loss.year - registered.year) * 12 + (loss.month - registered.month)
    if loss.day < registered.day:
        months -= 1
    return months


@dataclass(frozen=True)
class AssessedLine:
    description: str
    category: str
    amount: Decimal
    rate: Decimal
    depreciation: Decimal

    @property
    def net(self) -> Decimal:
        return self.amount - self.depreciation


def deductible_for(engine_cc: int) -> Decimal:
    """DED-1 as the site's solution states it: 1000 up to 1500 cc, 2000 above."""
    return Decimal("1000") if engine_cc <= 1500 else Decimal("2000")


def metal_rate(age_months: int, bands: list[list[str]]) -> Decimal:
    """bands: [[max_age_months, rate], ...] sorted by age. The first band that covers the age gives the rate."""
    for max_age, rate in bands:
        if age_months <= int(max_age):
            return Decimal(rate)
    return Decimal(bands[-1][1])  # older than every band: use the last rate


def line_rate(category: str, age_months: int, table: dict, zero_dep: bool) -> Decimal:
    if zero_dep:
        return Decimal("0")  # ADD-ZD: zero depreciation add-on removes depreciation on parts
    if category == "metal":
        return metal_rate(age_months, table["metal_by_age_months"])
    return Decimal(table[category])


def assess_lines(
    items: list[dict], age_months: int, table: dict, zero_dep: bool
) -> list[AssessedLine]:
    """items: [{'description', 'category', 'amount' as str}]. Each depreciation is rounded half up to paise."""
    lines = []
    for item in items:
        amount = Decimal(item["amount"])
        rate = line_rate(item["category"], age_months, table, zero_dep)
        depreciation = to_cents(amount * rate / Decimal("100"))  # rates are percentages, e.g. 50 for 50%
        lines.append(AssessedLine(item["description"], item["category"], amount, rate, depreciation))
    return lines


def assess_claim(
    lines: list[AssessedLine], *, engine_cc: int, idv: Decimal
) -> dict[str, Decimal | bool]:
    """Payable = gross - depreciation - deductible, capped at IDV. Total loss (gross > 75% IDV) pays IDV - deductible."""
    gross = sum((line.amount for line in lines), Decimal("0"))
    depreciation = sum((line.depreciation for line in lines), Decimal("0"))
    deductible = deductible_for(engine_cc)
    total_loss = gross > (TOTAL_LOSS_RATIO * idv).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if total_loss:
        payable = idv - deductible
    else:
        payable = min(max(gross - depreciation - deductible, Decimal("0")), idv)
    return {
        "gross": to_cents(gross),
        "depreciation": to_cents(depreciation),
        "deductible": deductible,
        "total_loss": total_loss,
        "payable": to_cents(payable),
    }
