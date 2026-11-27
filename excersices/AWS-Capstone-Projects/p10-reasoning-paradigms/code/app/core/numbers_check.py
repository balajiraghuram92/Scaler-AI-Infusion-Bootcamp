"""Compare every number a draft claims with its authoritative source (CRITIC, ADR-006). Code compares; the model only rewrites."""

from decimal import Decimal

DEFAULT_TOLERANCE = Decimal("0.0005")  # 0.05 percent of the source value, relative, not a fixed gap


def verify_numbers(
    claims: dict[str, Decimal | None],
    sources: dict[str, Decimal],
    tolerance: Decimal = DEFAULT_TOLERANCE,
) -> list[str]:
    """One issue string per field that is missing or further from the source than the tolerance. [] means clean."""
    issues: list[str] = []
    for field, source_value in sources.items():
        claimed = claims.get(field)
        if claimed is None:
            issues.append(f"{field}: missing from the draft (source says {source_value})")
        elif abs(claimed - source_value) > tolerance * abs(source_value):
            issues.append(f"{field}: draft says {claimed}, source says {source_value}")
    return issues
