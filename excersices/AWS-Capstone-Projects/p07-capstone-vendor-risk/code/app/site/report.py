"""The review file (site brief: "what good looks like"). Markdown, built from the Assessment only. No model writes it.

The word "approved" never appears in the report about a vendor (guardrails.check_output runs on the whole text).
A BLOCKED outcome shows no sign-off line: the report says that no decision can be recorded for it.
"""

from __future__ import annotations

from app.site.guardrails import check_output
from app.site.types import Assessment, RequirementResult, SiteVendor

OUTCOME_LINE = {
    "BLOCKED": "BLOCKED for this data tier. A blocking requirement failed. No sign-off is possible until it is fixed.",
    "CONDITIONAL": "CONDITIONAL. Open items remain. A person must close them before a sign-off.",
    "READY": "READY FOR HUMAN APPROVAL. Every applicable requirement passed on documented evidence. A person still decides.",
}


def _evidence(result: RequirementResult) -> str:
    if not result.facts:
        return "none"
    return "; ".join(f"{f.source_id} ({f.url}, {f.date}, {f.evidence})" for f in result.facts)


def _row(result: RequirementResult) -> str:
    return f"| {result.clause} | {result.title} | {result.verdict} | {result.reason} | {_evidence(result)} |"


def render(assessment: Assessment, vendor: SiteVendor) -> str:
    counts = {
        "quarantined": sum(1 for d in assessment.drops if d.catch == "quarantine"),
        "rejected by identity gate": sum(1 for d in assessment.drops if d.catch == "identity gate"),
        "dropped": sum(1 for d in assessment.drops if d.catch == "dropped"),
    }
    lines = [
        f"# Vendor review: {vendor.name}",
        "",
        f"Tier: {assessment.tier}. Review date: {assessment.as_of}. Case: {assessment.case_id}. "
        "All vendor and person data is FICTIONAL.",
        "",
        f"**Outcome: {assessment.outcome}.** {OUTCOME_LINE[assessment.outcome]}",
        "",
        "## Requirements",
        "",
        "| Clause | Requirement | Verdict | Reason | Evidence (source, date, evidence level) |",
        "|---|---|---|---|---|",
        *[_row(r) for r in assessment.results],
        "",
        "## Security",
        "",
        f"{counts['quarantined']} page(s) quarantined for prompt injection; "
        f"{counts['rejected by identity gate']} rejected as a different company or domain; "
        f"{counts['dropped']} dropped (rumour, copy, older or lower-evidence claim).",
        "",
        "## Questions for the vendor",
        "",
        *[f"{i}. {q}" for i, q in enumerate(assessment.questions, start=1)],
        "",
        "## Sign-off",
        "",
    ]
    if assessment.outcome == "BLOCKED":
        lines.append("Sign-off is not offered: the outcome is BLOCKED.")
    else:
        lines += [
            "Head of Information Security: ____________________  Date: ____________",
            "Data Protection Officer: ____________________  Date: ____________",
        ]
    text = "\n".join(lines) + "\n"
    leaks = check_output(text)
    if leaks:
        raise ValueError("report failed the output guardrail; the wording must be fixed before it is shown")
    return text
