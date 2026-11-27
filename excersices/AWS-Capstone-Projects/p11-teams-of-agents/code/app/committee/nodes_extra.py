"""Optional committee nodes, each added to the graph only when its flag is on (flags.py).

Every value written to state is JSON-safe: Decimal values become strings before they leave a node.
"""

from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import RunnableConfig

from app.committee.contract_net import Bid, Seat, run_contract_net
from app.committee.devil_judge import review_debate
from app.committee.negotiation import negotiate
from app.committee.risk import DEFAULT_LIMITS, RiskLimits
from app.committee.schemas import Company
from app.committee.sizing import cap_for, size_position
from app.core.context import actor_from
from app.core.otel_hook import SpanSink, export_events
from app.core.retention import files_due

FOCUS_TASK = "Which seat should press hardest on this case?"


def make_size(limits: RiskLimits = DEFAULT_LIMITS, use_negotiation: bool = False):
    def size(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        company = Company.model_validate(state["company"])
        requested = Decimal(str(state["position_pct"]))
        conviction = Decimal(str(state.get("conviction", "1")))
        exposure = Decimal(str(state.get("current_exposure_pct", "0")))
        if not use_negotiation:
            return {"sized_pct": str(size_position(conviction, requested, company.volatility_pct, limits, exposure))}
        cap = cap_for(limits, exposure)
        if cap <= 0:  # the book is full: nothing to negotiate, and negotiate() refuses a zero cap
            return {"sized_pct": "0.0", "negotiation": {"agreed": False, "size_pct": "0.0", "rounds": 0,
                                                       "history": [], "needs_review": True}}
        pm = requested * conviction
        if company.volatility_pct > limits.max_volatility_pct:
            pm = pm / 2
        result = negotiate(pm_pct=pm, risk_pct=cap, cap_pct=cap)
        return {"sized_pct": result["size_pct"], "negotiation": result}

    return size


def committee_seats(company: Company) -> dict[str, Seat]:
    """Offline seats: each bid is a rule in code, so the award is repeatable. A live seat would wrap an LLM call."""
    vol = min(company.volatility_pct / Decimal(100), Decimal(1))
    return {
        "bull": lambda task: Bid("bull", 1 - vol, 300),
        "bear": lambda task: Bid("bear", Decimal("0.5"), 300),
        "risk": lambda task: Bid("risk", vol, 100),
    }


def make_allocate(max_cost_tokens: int = 500):
    def allocate(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        company = Company.model_validate(state["company"])
        result = run_contract_net(FOCUS_TASK, committee_seats(company), max_cost_tokens)
        bids = [{**b, "confidence": str(b["confidence"])} for b in result["bids"]]
        return {"focus_seat": result["winner"], "contract_net": {"task": FOCUS_TASK, "bids": bids}}

    return allocate


def make_review(llm: BaseChatModel):
    def review(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        company = Company.model_validate(state["company"])
        verdict = state["verdict"]
        out = review_debate(llm, company, verdict["final_decision"], state["risk"]["passed"],
                            state.get("transcript", []))
        # The judge can only downgrade a BUY to a PASS. An upgrade needs the chair, not a second opinion.
        final = out["final_decision"] if verdict["final_decision"] == "BUY" else "PASS"
        review = {**out, "final_decision": final, "changed": final != verdict["final_decision"]}
        return {"verdict": {**verdict, "final_decision": final, "review": review}}

    return review


def make_retention(records_dir: Path, keep_days: int):
    def retention(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        owner = actor_from(config)  # the caller's own folder only; nothing is deleted here
        due = files_due(records_dir, owner, keep_days, datetime.now(timezone.utc))
        return {"retention_due": [p.name for p in due]}

    return retention


def make_export(sink: SpanSink):
    def export(state: dict[str, Any], config: RunnableConfig) -> dict[str, Any]:
        return {"exported_spans": export_events(state.get("audit", []), sink)}

    return export
