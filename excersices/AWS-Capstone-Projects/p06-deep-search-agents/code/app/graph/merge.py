"""Merge node: assign source ids, resolve supersession, compute one verdict per check. No I/O and no model call."""
from collections.abc import Callable

from app.checks.conflicts import resolve_conflicts
from app.checks.verdicts import compute_verdict
from app.graph.deps import Deps
from app.graph.state import DiligenceState
from app.results import SourceRecord
from app.schemas import PageRecord


def assign_sources(
    pages: list[PageRecord], tier_of: Callable[[str], int]
) -> tuple[list[SourceRecord], dict[str, str]]:
    """One source per URL. Ids follow sorted URLs, so the same run always numbers its sources the same way."""
    by_url: dict[str, list[PageRecord]] = {}
    for record in pages:
        by_url.setdefault(record.url, []).append(record)
    sources: list[SourceRecord] = []
    ids: dict[str, str] = {}
    for index, url in enumerate(sorted(by_url), start=1):
        records = by_url[url]
        ids[url] = f"S{index}"
        first = records[0]
        sources.append(
            SourceRecord(
                source_id=f"S{index}",
                url=url,
                domain=first.domain,
                tier=tier_of(first.domain),
                published=first.published,
                fetched=first.fetched,
                check_ids=sorted({r.check_id for r in records}),
                stripped=max(r.stripped for r in records),
            )
        )
    return sources, ids


def make_merge_node(deps: Deps):
    def merge(state: DiligenceState) -> dict:
        sources, ids = assign_sources(state.get("pages", []), deps.trust.tier_of)
        claims = [c.model_copy(update={"source_id": ids[c.url]}) for c in state.get("claims", [])]
        resolved = resolve_conflicts(claims)
        verdicts = [
            compute_verdict(check, [c for c in resolved if c.check_id == check.id])
            for check in state["checks"]
        ]
        return {"sources": sources, "resolved": resolved, "verdicts": verdicts}

    return merge
