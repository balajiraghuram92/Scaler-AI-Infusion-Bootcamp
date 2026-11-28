"""Collect: order the hits, run the source checks (duplicate URLs, freshness window) and give each admitted source a stable id."""
from app.checks.sources import admit, domain_of
from app.graph.deps import Deps
from app.graph.state import ResearchState
from app.schemas import SearchHit, Source


def apply_page_cap(hits: list[SearchHit], max_pages: int) -> tuple[list[SearchHit], int]:
    """Keep the first max_pages hits (the caller sorts newest first) and count the rest. The run never admits more."""
    return hits[:max_pages], max(0, len(hits) - max_pages)


def make_collect_node(deps: Deps):
    def collect(state: ResearchState) -> dict:
        ordered = sorted(state.get("hits", []), key=lambda hit: (hit.url, hit.text))  # same order every run
        admitted, dropped = admit(ordered, deps.as_of, deps.max_age_days)
        admitted.sort(key=lambda hit: (hit.published, hit.url), reverse=True)  # newest first: S1 is freshest
        admitted, over_cap = apply_page_cap(admitted, deps.budget.max_pages)
        dropped = {**dropped, "page_cap": over_cap}
        sources = [
            Source(**hit.model_dump(), id=f"S{number}", domain=domain_of(hit.url))
            for number, hit in enumerate(admitted, start=1)
        ]
        return {"sources": sources, "dropped": dropped}

    return collect


def route_after_collect(state: ResearchState) -> str:
    return "write" if state.get("sources") else "finalize"
