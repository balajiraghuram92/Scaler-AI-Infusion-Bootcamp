"""Collect: order the hits, run the source checks (duplicate URLs, freshness window) and give each admitted source a stable id."""
from app.checks.sources import admit, domain_of
from app.graph.deps import Deps
from app.graph.state import ResearchState
from app.schemas import Source


def make_collect_node(deps: Deps):
    def collect(state: ResearchState) -> dict:
        ordered = sorted(state.get("hits", []), key=lambda hit: (hit.url, hit.text))  # same order every run
        admitted, dropped = admit(ordered, deps.as_of, deps.max_age_days)
        admitted.sort(key=lambda hit: (hit.published, hit.url), reverse=True)  # newest first: S1 is freshest
        sources = [
            Source(**hit.model_dump(), id=f"S{number}", domain=domain_of(hit.url))
            for number, hit in enumerate(admitted, start=1)
        ]
        return {"sources": sources, "dropped": dropped}

    return collect


def route_after_collect(state: ResearchState) -> str:
    return "write" if state.get("sources") else "finalize"
