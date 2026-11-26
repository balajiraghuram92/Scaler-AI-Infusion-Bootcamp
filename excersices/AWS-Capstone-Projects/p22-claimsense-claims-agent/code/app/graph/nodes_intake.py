"""Nodes: intake, extract documents, retrieve clauses. No LLM calls and no writes to the database here."""

from langchain_core.runnables import RunnableConfig

from app.domain.audit import append_audit
from app.domain.extract import extract_facts
from app.graph.config import user_id_from
from app.graph.deps import Deps
from app.graph.state import ClaimState
from app.schemas import ClaimIn


def make_intake(deps: Deps):
    def intake(state: ClaimState, config: RunnableConfig) -> dict:
        owner_id = user_id_from(config)  # the user who creates the claim is its owner
        claim = ClaimIn.model_validate(state["claim"])  # second boundary check, inside the graph
        deps.policies.terms_for(claim.policy_id)  # raises ValueError for an unknown policy
        if claim.vehicle_class not in deps.policies.class_medians:
            raise ValueError(f"unknown vehicle class: {claim.vehicle_class}")
        return {
            "claim": claim.model_dump(mode="json"),
            "owner_id": owner_id,
            "audit": append_audit(
                state.get("audit", []),
                step="intake",
                user_id=owner_id,
                summary="claim accepted",
            ),
        }

    return intake


def extract_documents(state: ClaimState, config: RunnableConfig) -> dict:
    facts = extract_facts(state["claim"]["documents"])  # raises ExtractionError on bad input
    return {
        "facts": facts,
        "audit": append_audit(
            state.get("audit", []),
            step="extract_documents",
            user_id=user_id_from(config),
            summary=f"facts read: {sorted(facts)}",
        ),
    }


def make_retrieve(deps: Deps):
    def retrieve_clauses(state: ClaimState, config: RunnableConfig) -> dict:
        clauses = deps.policies.select_clauses(state["claim"]["incident_description"])
        rows = [{"clause_id": clause.clause_id, "text": clause.text} for clause in clauses]
        return {
            "clauses": rows,
            "audit": append_audit(
                state.get("audit", []),
                step="retrieve_clauses",
                user_id=user_id_from(config),
                summary=f"retrieved: {[row['clause_id'] for row in rows]}",
            ),
        }

    return retrieve_clauses
