"""Check worker: one run per check and round, in parallel (Send). It searches once, then reads up to its page quota of hits
through graph/page.py, stopping early at the wall-clock limit or its token quota. It never writes a verdict."""
from typing import TYPE_CHECKING

from app.budget import STOP_PAGE_CAP, STOP_TOKEN_CAP, STOP_WALL_CLOCK, expired
from app.graph.page import read_page
from app.graph.state import WorkerInput
from app.schemas import CheckSpec, SearchHit
from app.sources.urls import unique_hits

if TYPE_CHECKING:
    from app.graph.deps import Deps

SEARCH_RESULTS = 4  # hits asked for per check; the page quota decides how many are read
ROUND_TWO_SUFFIX = " official statement"  # the second-round query angle: ask for the company's own wording


def query_for(check: CheckSpec, round_no: int) -> str:
    return check.description if round_no == 1 else check.description + ROUND_TWO_SUFFIX


def _empty(check_id: str) -> dict:
    return {
        "searched": [check_id],
        "pages": [],
        "claims": [],
        "errors": [],
        "drops": [],
        "budget_notes": [],
        "stop_reasons": [],
        "tokens": [],
        "trace": [],
    }


def make_worker_node(deps: "Deps"):
    async def check_worker(payload: WorkerInput) -> dict:
        check, started = payload["check"], payload["started_at"]
        round_no = payload["round"]
        if expired(started, deps.clock(), deps.budget.timeout_s):
            return {
                "budget_notes": [f"wall-clock limit reached before {check.id}; not searched"],
                "stop_reasons": [STOP_WALL_CLOCK],
                "trace": [{"step": "search", "check": check.id, "result": "wall-clock limit"}],
            }
        update = _empty(check.id)
        query = query_for(check, round_no)
        try:
            hits = await deps.gate.run("search", deps.search.search, query, SEARCH_RESULTS)
        except Exception as exc:  # outage or bad key: record the type name; other workers keep going
            update["errors"].append(f"{check.id} search: {type(exc).__name__}")
            return update
        fresh_hits = [h for h in unique_hits(hits) if h.url not in set(payload["seen"])]
        update["trace"].append({"step": "search", "check": check.id, "round": round_no, "hits": len(hits), "new": len(fresh_hits)})
        if round_no > 1 and not fresh_hits:
            update["budget_notes"].append(f"round {round_no} for {check.id}: no new pages")
        await _read_hits(deps, check, fresh_hits, payload["quota"], payload["token_quota"], started, update)
        return update

    return check_worker


async def _read_hits(
    deps: "Deps",
    check: CheckSpec,
    hits: list[SearchHit],
    quota: int,
    token_quota: int,
    started: float,
    update: dict,
) -> None:
    if len(hits) > quota:
        update["budget_notes"].append(f"page cap: {len(hits) - quota} hit(s) for {check.id} not read")
        update["stop_reasons"].append(STOP_PAGE_CAP)
    for hit in hits[:quota]:
        if expired(started, deps.clock(), deps.budget.timeout_s):
            update["budget_notes"].append(f"wall-clock limit reached during {check.id} reads")
            update["stop_reasons"].append(STOP_WALL_CLOCK)
            return
        if sum(update["tokens"]) >= token_quota:
            update["budget_notes"].append(f"token quota used up for {check.id}; remaining hits not read")
            update["stop_reasons"].append(STOP_TOKEN_CAP)
            return
        await read_page(deps, check, hit, update)
