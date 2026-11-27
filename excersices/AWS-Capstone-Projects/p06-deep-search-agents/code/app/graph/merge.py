"""Merge node: one source per URL, copies grouped under their origin, supersession and conflicts resolved, then one verdict per
check. No I/O and no model call. Runs after every round, over everything read so far."""
from collections.abc import Callable

from app.checks.conflicts import resolve_conflicts
from app.checks.reliability import completeness, weighted_reliability
from app.checks.verdicts import compute_verdict
from app.graph.state import DiligenceState
from app.results import SourceRecord
from app.schemas import PageRecord
from app.sources.copies import origin_domains


def assign_sources(
    pages: list[PageRecord],
    tier_of: Callable[[str], int],
    origin_of: dict[str, str],
    claim_scores: dict[str, float],
) -> tuple[list[SourceRecord], dict[str, str]]:
    """One source per URL. Ids follow sorted URLs, so the same run always numbers its sources the same way.
    claim_scores maps a URL to the best freshness score of its claims; a URL absent from it has no grounded claim."""
    by_url: dict[str, list[PageRecord]] = {}
    for record in pages:
        by_url.setdefault(record.url, []).append(record)
    sources: list[SourceRecord] = []
    ids: dict[str, str] = {}
    for index, url in enumerate(sorted(by_url), start=1):
        records = by_url[url]
        first = records[0]
        tier = tier_of(first.domain)
        score = weighted_reliability(
            tier,
            claim_scores.get(url, 0.0),
            first.identity,
            completeness(first.published is not None, url in claim_scores),
        )
        ids[url] = f"S{index}"
        sources.append(
            SourceRecord(
                source_id=f"S{index}",
                url=url,
                domain=first.domain,
                origin=origin_of.get(url, first.domain),
                tier=tier,
                published=first.published,
                fetched=first.fetched,
                check_ids=sorted({r.check_id for r in records}),
                status=first.status,
                identity=first.identity,
                stripped=max(r.stripped for r in records),
                reliability=score,
            )
        )
    return sources, ids


def make_merge_node(deps):
    def merge(state: DiligenceState) -> dict:
        pages = state.get("pages", [])
        origin_of = origin_domains([p for p in pages if p.status == "used"], deps.tier_of) if deps.validate else {}
        claim_scores: dict[str, float] = {}
        for claim in state.get("claims", []):
            claim_scores[claim.url] = max(claim_scores.get(claim.url, 0.0), claim.freshness_score)
        sources, ids = assign_sources(pages, deps.tier_of, origin_of, claim_scores)
        claims = [
            c.model_copy(update={"source_id": ids[c.url], "origin": origin_of.get(c.url, c.domain)})
            for c in state.get("claims", [])
        ]
        resolved = resolve_conflicts(claims)
        verdicts = [
            compute_verdict(check, [c for c in resolved if c.check_id == check.id]) for check in state["checks"]
        ]
        trace = [
            {"step": "verdict", "check": v.check_id, "verdict": v.verdict, "confidence": v.confidence}
            for v in verdicts
        ]
        return {"sources": sources, "resolved": resolved, "verdicts": verdicts, "trace": trace}

    return merge
