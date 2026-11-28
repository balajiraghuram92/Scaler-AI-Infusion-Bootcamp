"""Supersession and unresolved conflicts. For one check, the newest dated claim is the winner. If a claim with a different
value is dated within CONFLICT_WINDOW_DAYS of the winner, nothing is superseded: the conflict is unresolved and the verdict
says so. Otherwise older claims with a different value are superseded by the winner. Superseded claims stay in the record."""
from collections import defaultdict
from datetime import timedelta

from app.schemas import Claim
from app.text import same_value

CONFLICT_WINDOW_DAYS = 30


def resolve_conflicts(claims: list[Claim]) -> list[Claim]:
    groups: dict[str, list[Claim]] = defaultdict(list)
    for claim in claims:
        groups[claim.check_id].append(claim)
    resolved: list[Claim] = []
    for group in groups.values():
        resolved.extend(_supersede(group))
    return resolved


def _supersede(group: list[Claim]) -> list[Claim]:
    dated = [c for c in group if c.published is not None and c.freshness != "future"]
    if not dated:
        return group
    newest = max(c.published for c in dated)
    # the lowest source id wins a tie, so reruns agree whatever order the parallel workers finished in
    winner = min((c for c in dated if c.published == newest), key=lambda c: c.source_id)
    close = [
        c
        for c in dated
        if not same_value(c.value, winner.value) and newest - c.published <= timedelta(days=CONFLICT_WINDOW_DAYS)
    ]
    if close:
        return group  # unresolved: nothing is superseded, the verdict reports the conflict
    updated: list[Claim] = []
    for claim in group:
        older = (
            claim.published is not None
            and claim.freshness != "future"
            and claim.published < newest
            and not same_value(claim.value, winner.value)
        )
        updated.append(claim.model_copy(update={"superseded_by": winner.source_id}) if older else claim)
    return updated
