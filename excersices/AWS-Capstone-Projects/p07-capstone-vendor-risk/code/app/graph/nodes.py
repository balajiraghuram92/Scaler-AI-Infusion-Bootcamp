"""Intake, policy answers, rule match and the merge rule. Each node is a plain function.

The model and the policy store are closed over by a factory, so the tests and the live run call the same code.
"""

from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import RunnableConfig

from app.graph.router import grade_policy_finding, route_research
from app.graph.state import ReviewState
from app.matcher.rules import match_requirement
from app.policy.answer import answer_requirement
from app.policy.store import PolicyStore
from app.schemas import Finding, Requirement, Vendor


def intake(state: ReviewState, config: RunnableConfig) -> dict:
    """Validate the request and record who asked. user_id comes from the run config, never from the request body."""
    configurable = config.get("configurable", {})
    user_id = str(configurable.get("user_id") or "").strip()
    thread_id = str(configurable.get("thread_id") or "").strip()
    if not user_id or not thread_id:
        raise ValueError("user_id and thread_id must be set in the run config")
    vendor = Vendor.model_validate(state["vendor"])
    requirements = [Requirement.model_validate(item) for item in state["requirements"]]
    ids = [r.requirement_id for r in requirements]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("requirements must be non-empty, with unique requirement_id values")
    return {
        "user_id": user_id,
        "review_id": thread_id,
        "vendor": vendor.model_dump(mode="json"),
        "requirements": [r.model_dump(mode="json") for r in requirements],
        "answers": state.get("answers") or {},
        "stopped_reason": None,
    }


def make_policy_node(model: BaseChatModel, store: PolicyStore):
    def policy_answers(state: ReviewState) -> dict:
        """One policy answer per must-have requirement. A 'met' answer must also pass the policy grader."""
        findings: list[dict] = []
        for raw in state["requirements"]:
            requirement = Requirement.model_validate(raw)
            if not requirement.must_have:
                continue
            finding = answer_requirement(requirement, state["user_id"], model=model, store=store)
            finding = grade_policy_finding(model, requirement, finding)
            findings.append(finding.model_dump(mode="json"))
        return {"policy_findings": findings}

    return policy_answers


def combine_findings(rule: Finding, policy: Finding | None) -> Finding:
    """Rules first, LLM second (ADR-003). A decided rule stands. A not_met from either side wins.
    An undecided rule takes the policy answer. A policy 'met' is attached as citations only when it agrees."""
    if policy is None:
        return rule
    if rule.verdict == "unknown":
        return policy
    verdict = "not_met" if "not_met" in (rule.verdict, policy.verdict) else "met"
    citations = policy.citations if policy.verdict == verdict else []
    return Finding(
        requirement_id=rule.requirement_id,
        verdict=verdict,
        citations=citations,
        rationale=f"rules: {rule.rationale} | policy: {policy.rationale}",
    )


def rule_match(state: ReviewState) -> dict:
    """Match each requirement against the request's answers, merge with the policy answer, then route."""
    vendor = Vendor.model_validate(state["vendor"])
    requirements = [Requirement.model_validate(item) for item in state["requirements"]]
    answers = state.get("answers") or {}
    policy = {f["requirement_id"]: Finding.model_validate(f) for f in state.get("policy_findings", [])}
    findings: list[dict] = []
    for requirement in requirements:
        rule = match_requirement(requirement, answers.get(requirement.requirement_id, {}))
        merged = combine_findings(rule, policy.get(requirement.requirement_id))
        findings.append(merged.model_dump(mode="json"))
    route = route_research(vendor, requirements)
    return {"findings": findings, "route_research": route.run, "route_reason": route.reason}
