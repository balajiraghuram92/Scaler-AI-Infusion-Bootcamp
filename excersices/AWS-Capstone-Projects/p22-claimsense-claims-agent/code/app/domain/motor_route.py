"""Three queues and the override rule (site M3 and M4). Pure Python; the LLM only supplies the recommendation.

AUTO_APPROVE: covered, fraud score under 25, payable at or under the limit, no total loss, confident coverage.
ADJUSTER_REVIEW: fraud score 25 to 49, any recommended rejection, total loss, payable above the limit, or low confidence.
SIU_INVESTIGATION: fraud score 50 or more.
"""

from decimal import Decimal

AUTO_APPROVE = "AUTO_APPROVE"
ADJUSTER_REVIEW = "ADJUSTER_REVIEW"
SIU_INVESTIGATION = "SIU_INVESTIGATION"
ADJUSTER_FROM = 25
SIU_FROM = 50


def choose_queue(
    *,
    fraud_score: int,
    recommendation: str,
    total_loss: bool,
    payable: Decimal,
    auto_limit: Decimal,
    coverage_confident: bool,
) -> str:
    if fraud_score >= SIU_FROM:
        return SIU_INVESTIGATION
    if fraud_score >= ADJUSTER_FROM or recommendation == "REJECT" or total_loss:
        return ADJUSTER_REVIEW
    if payable > auto_limit or not coverage_confident:
        return ADJUSTER_REVIEW
    return AUTO_APPROVE


def override_needs_note(ai_recommendation: str, reviewer_action: str, note: str) -> bool:
    """True when the reviewer's decision differs from the AI's and no written note was given. The API returns 400."""
    decision = "APPROVE" if reviewer_action == "approve" else "REJECT"
    return decision != ai_recommendation and not note.strip()


def approval_blocked_by_policy(policy_issues: list, reviewer_action: str) -> bool:
    """A claim that failed the policy check has no coverage and no amount, so no reviewer can approve it (DESIGN s.12, item 16).

    The API answers 400 before any state change, and the graph refuses it too.
    """
    return bool(policy_issues) and reviewer_action == "approve"
