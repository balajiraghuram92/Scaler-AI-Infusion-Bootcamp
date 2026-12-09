"""Compiled LangGraph for investment_committee: parallel seats -> debate -> chair -> judge -> HITL -> audit."""

import hmac
import re
import uuid
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from bots.investment_committee.chair import make_chair, route_after_chair
from bots.investment_committee.debate import make_debater, route_after_bear
from bots.investment_committee.devil_judge import make_devil_judge_node
from bots.investment_committee.risk import CONFIDENCE_FLOOR, DEFAULT_LIMITS, RiskLimits, make_risk_officer
from bots.investment_committee.schemas import Company, load_companies
from bots.investment_committee.seats import make_fundamental_seat, make_risk_seat, make_technical_seat
from bots.investment_committee.state import CommitteeState
from bots.investment_committee.store import CommitteeStore, canonical_sha256

SEAT_NODES = ["seat_technical", "seat_fundamental", "seat_risk"]
_PCT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%")


def parse_committee_message(message: str, companies: dict[str, Company]) -> tuple[str, str]:
    upper = message.upper()
    company_id = next((cid for cid in companies if cid in upper), None)
    if company_id is None:
        lower = message.lower()
        company_id = next(
            (cid for cid, comp in companies.items() if comp.name.split()[0].lower() in lower),
            next(iter(companies)),
        )
    pct_match = _PCT_RE.search(message)
    position_pct = pct_match.group(1) if pct_match else "2.5"
    return company_id, position_pct


def build_committee_graph(
    llm: BaseChatModel,
    store: CommitteeStore,
    *,
    companies: dict[str, Company] | None = None,
    limits: RiskLimits = DEFAULT_LIMITS,
    confidence_floor: int = CONFIDENCE_FLOOR,
    checkpointer: BaseCheckpointSaver[Any] | bool | None = None,
):
    """Build investment committee graph. Pass checkpointer=False when mounting as a subgraph."""
    catalog = companies if companies is not None else load_companies()

    def supervisor_intake(state: CommitteeState, config: RunnableConfig) -> dict[str, Any]:
        configurable = config.get("configurable") or {}
        user_id = str(configurable.get("user_id") or "").strip()
        if not user_id:
            raise ValueError("user_id is required in RunnableConfig['configurable']")
        msg = str(state.get("message") or "")
        cid = str(state.get("company_id") or "")
        pct = str(state.get("position_pct") or "")
        if not cid or cid not in catalog:
            parsed_cid, parsed_pct = parse_committee_message(msg, catalog)
            cid = parsed_cid
            pct = pct or parsed_pct
        company = catalog[cid]
        case_id = str(state.get("case_id") or f"IC-{uuid.uuid4().hex[:8].upper()}")
        return {
            "case_id": case_id,
            "company_id": cid,
            "position_pct": pct or "2.5",
            "current_exposure_pct": str(state.get("current_exposure_pct") or "0"),
            "company": company.model_dump(mode="json"),
            "rounds": 0,
            "audit": [{"node": "supervisor_intake", "case_id": case_id, "company_id": cid, "user_id": user_id}],
        }

    def human_approval(state: CommitteeState, config: RunnableConfig) -> dict[str, Any]:
        verdict = dict(state["verdict"])
        company_id = str(state["company_id"])
        position_pct = str(state["position_pct"])
        case_id = str(state["case_id"])
        review = state.get("review") or {}
        payload_core = {
            "case_id": case_id,
            "company_id": company_id,
            "position_pct": position_pct,
            "final_decision": verdict["final_decision"],
            "confidence": verdict["confidence"],
        }
        payload_hash = canonical_sha256(payload_core)
        card = {
            "kind": "approval",
            "title": f"Approve {verdict['final_decision']} on {company_id}",
            "summary": review.get("rationale") or verdict.get("rationale", ""),
            "details": [
                {"label": "Company", "value": company_id},
                {"label": "Proposed Size", "value": f"{position_pct}% NAV"},
                {"label": "Chair Confidence", "value": f"{verdict['confidence']}/100"},
                {"label": "Judge Verdict", "value": str(review.get("judge_verdict", "N/A"))},
            ],
            "total": f"{position_pct}% NAV",
            "payload": {**payload_core, "payload_hash": payload_hash},
        }
        decision = interrupt(card)
        approved = False
        reason = "rejected_by_human"
        if isinstance(decision, dict) and decision.get("decision") == "approve":
            incoming_hash = str(decision.get("payload_hash") or "")
            if incoming_hash and hmac.compare_digest(incoming_hash, payload_hash):
                approved = True
                reason = "approved"
            else:
                reason = "payload_hash_mismatch"
                verdict["final_decision"] = "PASS"
        else:
            verdict["final_decision"] = "PASS"
        return {
            "verdict": verdict,
            "approval_result": {"approved": approved, "reason": reason, "payload_hash": payload_hash},
            "audit": [{"node": "human_approval", "approved": approved, "reason": reason}],
        }

    def write_audit(state: CommitteeState, config: RunnableConfig) -> dict[str, Any]:
        configurable = config.get("configurable") or {}
        user_id = str(configurable.get("user_id") or "").strip()
        thread_id = str(configurable.get("thread_id") or state.get("case_id") or "default")
        verdict = state.get("verdict") or {}
        approval = state.get("approval_result") or {"approved": False, "reason": "not_required", "payload_hash": ""}
        record = {
            "decision_id": uuid.uuid4().hex,
            "case_id": state["case_id"],
            "company_id": state["company_id"],
            "position_pct": state["position_pct"],
            "final_decision": verdict.get("final_decision", "PASS"),
            "confidence": verdict.get("confidence", 0),
            "needs_review": verdict.get("needs_review", False),
            "seat_opinions": state.get("seat_opinions", []),
            "risk": state.get("risk", {}),
            "review": state.get("review"),
            "approval": approval,
            "payload_hash": approval.get("payload_hash", ""),
            "inputs_sha256": canonical_sha256(
                {"company_id": state["company_id"], "position_pct": state["position_pct"]}
            ),
            "audit": state.get("audit", []),
        }
        decision_id = store.save_decision(user_id=user_id, thread_id=thread_id, record=record)
        summary_lines = [
            f"## Investment Committee Decision: **{record['final_decision']}** ({state['company_id']} @ {state['position_pct']}% NAV)",
            f"- **Confidence:** {record['confidence']}/100 (needs_review={record['needs_review']})",
            f"- **Risk gate passed:** {state.get('risk', {}).get('passed')}",
            f"- **Rationale:** {verdict.get('rationale', '')}",
            f"- **Approval:** {approval.get('reason')} · **Decision ID:** `{decision_id}`",
        ]
        return {
            "decision_id": decision_id,
            "reply": "\n".join(summary_lines),
            "audit": [{"node": "write_audit", "decision_id": decision_id}],
        }

    builder = StateGraph(CommitteeState)
    builder.add_node("supervisor_intake", supervisor_intake)
    builder.add_node("seat_technical", make_technical_seat())
    builder.add_node("seat_fundamental", make_fundamental_seat())
    builder.add_node("seat_risk", make_risk_seat(limits))
    builder.add_node("bull", make_debater(llm, "bull"))
    builder.add_node("bear", make_debater(llm, "bear"))
    builder.add_node("risk_officer", make_risk_officer(limits))
    builder.add_node("chair", make_chair(llm, confidence_floor))
    builder.add_node("devil_judge", make_devil_judge_node(llm))
    builder.add_node("human_approval", human_approval)
    builder.add_node("write_audit", write_audit)

    builder.add_edge(START, "supervisor_intake")
    for seat in SEAT_NODES:
        builder.add_edge("supervisor_intake", seat)  # parallel fan-out across 3 seats
    builder.add_edge(SEAT_NODES, "bull")             # fan-in to debate
    builder.add_edge("bull", "bear")
    builder.add_conditional_edges("bear", route_after_bear, {"bull": "bull", "risk_officer": "risk_officer"})
    builder.add_edge("risk_officer", "chair")
    builder.add_conditional_edges(
        "chair",
        route_after_chair,
        {"devil_judge": "devil_judge", "write_audit": "write_audit"},
    )
    builder.add_edge("devil_judge", "human_approval")
    builder.add_edge("human_approval", "write_audit")
    builder.add_edge("write_audit", END)

    compiled_checkpointer = None if checkpointer is False else (checkpointer or MemorySaver())
    return builder.compile(checkpointer=compiled_checkpointer)
