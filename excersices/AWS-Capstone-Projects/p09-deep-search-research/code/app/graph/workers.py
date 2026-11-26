"""Search worker: one run per sub-question, in parallel (LangGraph Send). Checks the deadline, trims to its page
quota, and records a failure instead of failing the whole run."""
from app.budget import expired
from app.graph.deps import Deps
from app.graph.state import WorkerInput


def make_worker_node(deps: Deps):
    def search_worker(payload: WorkerInput) -> dict:
        sub = payload["sub_question"]
        if expired(payload["started_at"], deps.clock(), deps.budget.timeout_s):
            return {"budget_notes": [f"wall-clock limit reached before searching: {sub}"]}
        try:
            hits = deps.search.search(sub, max_results=payload["quota"])
        except Exception as exc:  # outage, rate limit or bad key: keep the other workers' results
            return {"errors": [f"{sub}: {type(exc).__name__}"]}
        return {"hits": hits[: payload["quota"]], "searched": [sub]}

    return search_worker
