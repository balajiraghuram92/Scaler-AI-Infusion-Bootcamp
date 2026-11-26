"""Verdict rules in plain Python. The model never sets a verdict. Inputs: one check and its claims after merge.

Rules, in order:
1. Only fresh claims that were not superseded can support a verdict.
2. If the newest fresh values disagree (same date), the verdict is unknown.
3. The current value is corroborated when a tier 1 source states it, or when two different tier 1 or 2 domains do.
4. A corroborated current value that matches the asserted value is verified; one that differs is contradicted.
5. Anything else is unknown, and the reason says why.
"""
from app.results import Verdict
from app.schemas import CheckSpec, Claim

MIN_DOMAINS = 2  # distinct tier 1 or 2 domains needed when no tier 1 source states the value


def normalize_value(value: str) -> str:
    """Collapse spaces, lower-case, drop a trailing full stop. '1.5 %' and '1.5%' differ; 'Active.' and 'active' do not."""
    return " ".join(value.split()).casefold().rstrip(".")


def corroborated(claims: list[Claim]) -> bool:
    if any(claim.tier == 1 for claim in claims):
        return True
    return len({claim.domain for claim in claims if claim.tier <= 2}) >= MIN_DOMAINS


def compute_verdict(check: CheckSpec, claims: list[Claim]) -> Verdict:
    asserted = normalize_value(check.asserted_value)
    superseded = sorted({c.source_id for c in claims if c.superseded_by is not None})
    current = [c for c in claims if c.freshness == "fresh" and c.superseded_by is None]
    if not current:
        return _unknown(check, "no fresh, current evidence", superseded=superseded)

    values = {c.value for c in current}
    current_ids = sorted({c.source_id for c in current})
    if len(values) > 1:
        return _unknown(
            check,
            "two sources give different values on the newest date",
            conflicting=current_ids,
            superseded=superseded,
        )

    value = values.pop()
    if not corroborated(current):
        return _unknown(
            check,
            "the newest value comes from one domain below tier 1; needs a tier 1 source or two tier 1-2 domains",
            current_value=value,
            conflicting=[] if value == asserted else current_ids,
            superseded=superseded,
        )

    if value == asserted:
        return Verdict(
            check_id=check.id,
            asserted_value=check.asserted_value,
            verdict="verified",
            current_value=value,
            reason="newest fresh value matches the asserted value and is corroborated",
            supporting=current_ids,
            superseded=superseded,
        )
    return Verdict(
        check_id=check.id,
        asserted_value=check.asserted_value,
        verdict="contradicted",
        current_value=value,
        reason="newest fresh value differs from the asserted value and is corroborated",
        conflicting=current_ids,
        superseded=superseded,
    )


def _unknown(
    check: CheckSpec,
    reason: str,
    *,
    current_value: str | None = None,
    conflicting: list[str] | None = None,
    superseded: list[str] | None = None,
) -> Verdict:
    return Verdict(
        check_id=check.id,
        asserted_value=check.asserted_value,
        verdict="unknown",
        current_value=current_value,
        reason=reason,
        conflicting=conflicting or [],
        superseded=superseded or [],
    )
