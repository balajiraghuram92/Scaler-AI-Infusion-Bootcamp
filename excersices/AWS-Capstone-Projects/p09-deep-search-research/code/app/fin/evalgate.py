"""Golden-set checks in plain Python: a metric match against expected numbers, and the regression gate that blocks a change.
The gate compares absolute points on a 0 to 1 score, so 0.92 to 0.88 is a 4-point drop (ADR-005)."""
from decimal import Decimal

from app.fin.models import CompanyMetrics

MAX_DROP = 0.05  # block the change when a score falls by more than 5 points
TOLERANCE = Decimal("0.1")  # one display digit, as the site shows its figures


def regression_gate(previous: float, current: float, max_drop: float = MAX_DROP) -> bool:
    """True when the change may ship: the score fell by no more than max_drop."""
    return previous - current <= max_drop


def metric_matches(actual: Decimal | None, expected: Decimal, tolerance: Decimal = TOLERANCE) -> bool:
    """An unknown value never matches. A known value matches when it is within the tolerance."""
    if actual is None:
        return False
    return abs(actual - expected) <= tolerance


def score_metrics(actual: CompanyMetrics, expected: dict[str, Decimal]) -> float:
    """Share of the expected fields that match, for example {'revenue': Decimal('60922.0'), 'pe_ratio': Decimal('68.5')}."""
    if not expected:
        return 0.0
    hits = [metric_matches(getattr(actual, name), value) for name, value in expected.items()]
    return sum(hits) / len(hits)
