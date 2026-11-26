"""Combine rule findings and the LLM suggestion into one decision. Rules decide; the LLM can only add a referral."""
from app.kyc.schemas import Decision, KycDecision, RuleFinding


def _build(
    decision: Decision,
    reasons: list[str],
    findings: list[RuleFinding],
    rationale: str,
    rationale_valid: bool,
) -> KycDecision:
    return KycDecision(
        decision=decision,
        reasons=reasons,
        rule_findings=findings,
        rationale=rationale,
        rationale_valid=rationale_valid,
    )


def decide(
    findings: list[RuleFinding],
    *,
    suggestion: str | None,
    rationale: str,
    rationale_valid: bool,
) -> KycDecision:
    fails = [f.evidence for f in findings if f.status == "fail"]
    reviews = [f.evidence for f in findings if f.status == "review"]
    if fails:
        return _build("reject", fails, findings, rationale, rationale_valid)
    if reviews:
        return _build("refer", reviews, findings, rationale, rationale_valid)
    if not rationale_valid:
        return _build("refer", ["rationale failed the schema check; routed to human review"],
                      findings, rationale, rationale_valid)
    if suggestion in ("refer", "reject"):
        return _build("refer", [f"LLM suggested {suggestion} without rule evidence; routed to human review"],
                      findings, rationale, rationale_valid)
    return _build("approve", ["all rule checks passed"], findings, rationale, rationale_valid)


def resolve_human(current: KycDecision, *, choice: str, note: str) -> KycDecision:
    """Apply a reviewer's answer. The KycDecision validator blocks approve-over-fail and reject-without-evidence."""
    return KycDecision(
        decision=choice,
        reasons=[f"human review: {note or 'no note given'}"],
        rule_findings=current.rule_findings,
        rationale=current.rationale,
        rationale_valid=current.rationale_valid,
    )
