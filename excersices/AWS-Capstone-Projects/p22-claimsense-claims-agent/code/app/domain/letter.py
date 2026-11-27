"""Customer letter from a fixed template. Amounts come from the payable calculation, never from an LLM.

The site's solution uses an LLM for the letter. This template is the offline, cheaper choice (ADR-005 notes the swap).
"""

from decimal import Decimal


def render_letter(*, claim_id: str, name: str, decision: str, payable: Decimal, reason: str, breakdown: dict[str, str]) -> str:
    if decision == "APPROVED":
        lines = [
            f"Your claim {claim_id} has been approved for Rs. {payable:,.2f}.",
            f"Assessed repair cost Rs. {breakdown['gross']}, less depreciation Rs. {breakdown['depreciation']} "
            f"and the compulsory deductible Rs. {breakdown['deductible']}.",
        ]
    else:
        lines = [
            f"We are unable to approve claim {claim_id}.",
            f"Reason: {reason}",
            "If you have more information, reply to this letter and a senior claims officer will review it.",
        ]
    return "\n".join([f"Dear {name},", "", *lines, "", "Claims Team"])
