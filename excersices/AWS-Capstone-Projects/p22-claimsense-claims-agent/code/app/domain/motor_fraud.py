"""Scored fraud signals with the site's points (solution page, section 8). Pure rules, no LLM.

Points are the site's values. The LLM's document-contradiction check only contributes its severity (high 25,
medium 10, low 0). The router turns the total score into a queue (domain/motor_route.py).
"""

from datetime import date, time
from decimal import Decimal

POINTS = {
    "EARLY_CLAIM": 25,            # accident within 30 days of policy start
    "WATCHLIST_GARAGE": 25,       # garage on the fraud watchlist
    "FIR_DATE_MISMATCH": 25,      # police report date differs from the claim form
    "REPEAT_CLAIMANT": 20,        # 2 or more claims on the policy in the previous 12 months
    "SURVEYOR_DOUBTS_CAUSE": 20,  # surveyor says the damage does not match the story
    "LATE_INTIMATION": 15,        # reported more than 7 days after the accident
    "ESTIMATE_INFLATED": 15,      # garage estimate above 140% of the surveyor's assessment
    "UNWITNESSED_NIGHT_ACCIDENT": 10,  # 22:00 to 05:00, no FIR and no witness
}
INCONSISTENCY_POINTS = {"high": 25, "medium": 10, "low": 0}


def late_intimation(loss: date, intimated: date) -> bool:
    return (intimated - loss).days > 7


def estimate_inflated(garage_estimate: Decimal, surveyor_amount: Decimal) -> bool:
    return garage_estimate > surveyor_amount * Decimal("1.4")


def repeat_claimant(prior_claim_dates: list[date], loss: date) -> bool:
    """Two or more earlier claims on the policy in the 12 months before the loss."""
    recent = [d for d in prior_claim_dates if 0 <= (loss - d).days <= 365]
    return len(recent) >= 2


def unwitnessed_night(loss_time: str, fir_filed: bool, witness: bool) -> bool:
    hour, minute = (int(part) for part in loss_time.split(":"))
    moment = time(hour, minute)
    at_night = moment >= time(22, 0) or moment < time(5, 0)
    return at_night and not fir_filed and not witness


def score_signals(codes: list[str], inconsistency_severity: str = "low") -> dict:
    """Sum the points for the signals that fired. Unknown codes raise, so a typo cannot score zero silently."""
    unknown = [code for code in codes if code not in POINTS]
    if unknown:
        raise ValueError(f"unknown fraud signal: {unknown}")
    signals = [{"code": code, "points": POINTS[code]} for code in sorted(set(codes))]
    if inconsistency_severity != "low":
        signals.append({"code": "DOCUMENT_INCONSISTENCY", "points": INCONSISTENCY_POINTS[inconsistency_severity]})
    return {"score": sum(s["points"] for s in signals), "signals": signals}
