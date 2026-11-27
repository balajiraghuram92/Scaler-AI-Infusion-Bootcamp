"""Hard policy checks in plain Python. A failure means no coverage or amount step runs (graph skips them).

Each issue is {"code", "clause", "detail"}, so the adjuster sees exactly what failed. Dates are ISO strings.
"""

from datetime import date


def _d(text: str) -> date:
    return date.fromisoformat(text)


def check_policy_facts(
    *,
    policy: dict,
    claim: dict,
    loss_date: str,
    licence_valid_till: str,
    claim_reg: str,
    own_damage_claimed: bool,
) -> list[dict]:
    """policy: {'policy_type' 'COMPREHENSIVE'|'THIRD_PARTY', 'start_date', 'end_date', 'vehicle_reg'}."""
    issues: list[dict] = []
    loss = _d(loss_date)
    if claim_reg.replace("-", "").upper() != policy["vehicle_reg"].replace("-", "").upper():
        issues.append({"code": "WRONG_VEHICLE", "clause": None,
                       "detail": f"claim is for {claim_reg} but policy covers {policy['vehicle_reg']}"})
    if not _d(policy["start_date"]) <= loss <= _d(policy["end_date"]):
        issues.append({"code": "POLICY_NOT_ACTIVE", "clause": None,
                       "detail": f"accident on {loss} is outside {policy['start_date']} to {policy['end_date']}"})
    if policy["policy_type"] == "THIRD_PARTY" and own_damage_claimed:
        issues.append({"code": "NO_OWN_DAMAGE_COVER", "clause": "TP-1",
                       "detail": "liability-only policy: damage to the insured's own car is not covered"})
    if _d(licence_valid_till) < loss:
        issues.append({"code": "LICENCE_EXPIRED", "clause": "EXC-5",
                       "detail": f"driver's licence expired on {licence_valid_till}, before the accident on {loss}"})
    return issues
