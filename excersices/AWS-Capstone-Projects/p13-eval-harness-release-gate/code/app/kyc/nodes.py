"""LangGraph nodes. Each node closes over injected dependencies: the LLM, the sanctions list and the as-of date.
No side-effecting writes happen above interrupt(); the only interrupt is in human_review, and it runs first."""
from collections.abc import Callable
from datetime import date
from typing import Any

from langchain_core.language_models import BaseChatModel
from langgraph.types import interrupt

from app.kyc.decision import decide, resolve_human
from app.kyc.rationale import build_messages, message_text, parse_rationale
from app.kyc.rules import run_rules
from app.kyc.schemas import Applicant, KycDecision, RuleFinding
from app.kyc.state import KycState
from app.observability.masking import mask_applicant_id

Node = Callable[[KycState], dict[str, Any]]


def make_nodes(*, llm: BaseChatModel, sanctions: list[dict[str, Any]], as_of: date) -> dict[str, Node]:
    def intake(state: KycState) -> dict[str, Any]:
        applicant = Applicant.model_validate(state["applicant"])
        return {
            "applicant": applicant.model_dump(mode="json"),
            "case_ref": mask_applicant_id(applicant.applicant_id),
        }

    def rules(state: KycState) -> dict[str, Any]:
        applicant = Applicant.model_validate(state["applicant"])
        findings = run_rules(applicant, as_of=as_of, sanctions=sanctions)
        return {"findings": [f.model_dump(mode="json") for f in findings]}

    def rationale(state: KycState) -> dict[str, Any]:
        findings = [RuleFinding.model_validate(f) for f in state["findings"]]
        response = llm.invoke(build_messages(findings))
        parsed = parse_rationale(message_text(response.content))
        usage = getattr(response, "usage_metadata", None) or {}
        return {
            "rationale": parsed.rationale if parsed else "",
            "rationale_valid": parsed is not None,
            "llm_suggestion": parsed.suggested_decision if parsed else None,
            "llm_usage": {
                "input_tokens": int(usage.get("input_tokens", 0)),
                "output_tokens": int(usage.get("output_tokens", 0)),
            },
        }

    def decide_node(state: KycState) -> dict[str, Any]:
        findings = [RuleFinding.model_validate(f) for f in state["findings"]]
        result = decide(
            findings,
            suggestion=state.get("llm_suggestion"),
            rationale=state.get("rationale", ""),
            rationale_valid=state["rationale_valid"],
        )
        return {"decision": result.model_dump(mode="json")}

    def human_review(state: KycState) -> dict[str, Any]:
        current = KycDecision.model_validate(state["decision"])
        answer = interrupt({
            "case_ref": state["case_ref"],
            "decision": current.decision,
            "reasons": current.reasons,
        })
        resolved = resolve_human(current, choice=answer["decision"], note=answer.get("note", ""))
        return {"decision": resolved.model_dump(mode="json")}

    return {
        "intake": intake,
        "rules": rules,
        "llm_rationale": rationale,
        "decide": decide_node,
        "human_review": human_review,
    }
