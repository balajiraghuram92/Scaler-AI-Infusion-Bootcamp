"""Verdict rules in plain Python. The model never sets a verdict. Input: one check and its claims after merge.

Rules, in order:
1. Only fresh claims that were not superseded can support a verdict.
2. If the current values disagree (an unresolved conflict within 30 days), the verdict is unknown.
3. The value is corroborated when a tier 1 origin states it, or when two distinct tier 1 or 2 origins do. Copies share an origin.
4. A corroborated value that matches the asserted value is verified; one that differs is contradicted.
5. Anything else is unknown, and the reason says why.
Confidence is a noisy-OR over the distinct origins behind the verdict: 1 - product(1 - reliability) (ADR-002)."""
from app.results import Verdict
from app.schemas import CheckSpec, Claim
from app.text import cluster_values, normalize_value, same_value

MIN_ORIGINS = 2  # distinct tier 1 or 2 origins needed when no tier 1 origin states the value
RELIABILITY = {1: 0.85, 2: 0.7, 3: 0.3}  # by tier; a starting point, reviewed in P7
CONFIDENCE_CAP = 0.99


def corroborated(claims: list[Claim]) -> bool:
    if any(claim.tier == 1 for claim in claims):
        return True
    return len({claim.origin or claim.domain for claim in claims if claim.tier <= 2}) >= MIN_ORIGINS


def noisy_or(claims: list[Claim]) -> float:
    best: dict[str, int] = {}  # origin -> best (lowest) tier among its claims
    for claim in claims:
        key = claim.origin or claim.domain
        best[key] = min(best.get(key, 3), claim.tier)
    disbelief = 1.0
    for tier in best.values():
        disbelief *= 1 - RELIABILITY[tier]
    return round(min(CONFIDENCE_CAP, 1 - disbelief), 3)


def compute_verdict(check: CheckSpec, claims: list[Claim]) -> Verdict:
    asserted = normalize_value(check.asserted_value)
    superseded = sorted({c.source_id for c in claims if c.superseded_by is not None})
    current = [c for c in claims if c.freshness == "fresh" and c.superseded_by is None]
    if not current:
        return _unknown(check, "no fresh, current evidence", superseded=superseded)

    values = cluster_values([c.value for c in current])  # 'ananya rao' and 'ananya rao ceo' are one value
    current_ids = sorted({c.source_id for c in current})
    if len(values) > 1:
        return _unknown(
            check,
            "two sources give different values within 30 days of the newest date",
            conflicting=current_ids,
            superseded=superseded,
        )

    value = values[0]
    if not corroborated(current):
        return _unknown(
            check,
            "the newest value comes from one origin below tier 1; needs a tier 1 source or two tier 1-2 origins",
            current_value=value,
            conflicting=[] if same_value(value, asserted) else current_ids,
            superseded=superseded,
        )

    verdict = "verified" if same_value(value, asserted) else "contradicted"
    reason = (
        "newest fresh value matches the asserted value and is corroborated"
        if verdict == "verified"
        else "newest fresh value differs from the asserted value and is corroborated"
    )
    return Verdict(
        check_id=check.id,
        key=check.key,
        asserted_value=check.asserted_value,
        verdict=verdict,
        current_value=value,
        confidence=noisy_or(current),
        reason=reason,
        supporting=current_ids if verdict == "verified" else [],
        conflicting=[] if verdict == "verified" else current_ids,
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
        key=check.key,
        asserted_value=check.asserted_value,
        verdict="unknown",
        current_value=current_value,
        reason=reason,
        conflicting=conflicting or [],
        superseded=superseded or [],
    )
