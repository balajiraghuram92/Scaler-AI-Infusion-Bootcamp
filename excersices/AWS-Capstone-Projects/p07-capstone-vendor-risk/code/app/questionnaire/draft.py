"""Draft questionnaire answers from findings. Deterministic: no model, no network.

A draft is built only from citation quotes. A finding with no citation, or with no matching requirement, is
needs_evidence and has an empty draft. Drafts go to a human reviewer before anything reaches the vendor.
"""

from typing import Literal

from app.schemas import Finding, QuestionnaireItem, Requirement


def draft_questionnaire(findings: list[Finding], requirements: list[Requirement]) -> list[QuestionnaireItem]:
    by_id = {r.requirement_id: r for r in requirements}
    items: list[QuestionnaireItem] = []
    for finding in findings:
        requirement = by_id.get(finding.requirement_id)
        if requirement is None:
            question = f"No requirement text found for {finding.requirement_id}."
            items.append(_item(finding, question, "", "needs_evidence"))
            continue
        question = f"Does the vendor meet this requirement? {requirement.text}"
        quotes = list(dict.fromkeys(c.quote for c in finding.citations))
        if quotes:
            items.append(_item(finding, question, " ".join(quotes), "drafted"))
        else:
            items.append(_item(finding, question, "", "needs_evidence"))
    return items


def _item(
    finding: Finding, question: str, draft_answer: str, status: Literal["drafted", "needs_evidence"]
) -> QuestionnaireItem:
    return QuestionnaireItem(
        requirement_id=finding.requirement_id,
        question=question,
        draft_answer=draft_answer,
        status=status,
    )
