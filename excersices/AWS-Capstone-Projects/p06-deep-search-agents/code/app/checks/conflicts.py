"""Supersession. For one check, the newest dated claim with a different value supersedes older claims that disagree with it.
Superseded claims stay in the record with superseded_by set. A tie on the newest date supersedes nothing;
the verdict then reports the conflict as unknown. Nothing is silently dropped."""
from collections import defaultdict

from app.schemas import Claim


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
    newest_claims = [c for c in dated if c.published == newest]
    if len({c.value for c in newest_claims}) > 1:
        return group  # same-day conflict: nobody wins, the verdict reports it
    winner = newest_claims[0]
    updated: list[Claim] = []
    for claim in group:
        is_older_conflict = (
            claim.published is not None
            and claim.freshness != "future"
            and claim.published < newest
            and claim.value != winner.value
        )
        updated.append(claim.model_copy(update={"superseded_by": winner.source_id}) if is_older_conflict else claim)
    return updated
