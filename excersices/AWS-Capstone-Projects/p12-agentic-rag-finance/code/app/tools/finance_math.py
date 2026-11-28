"""Ratio arithmetic and policy thresholds in Decimal. The model never does this maths: the agent's calculate tool calls these functions.
Thresholds are the site's fictional Future with Shivank Bank policy v3.2 (sections 2.1 to 2.3 and 3.2)."""

from decimal import ROUND_HALF_UP, Decimal

TWO_DP = Decimal("0.01")
QUICK_RATIO_MIN = Decimal("1.00")  # policy 2.1
CURRENT_RATIO_STANDARD = Decimal("1.50")  # policy 2.2: at or above this is standard
CURRENT_RATIO_PROHIBITED_BELOW = Decimal("1.25")  # policy 2.2: below this, new positions are prohibited
NET_DEBT_TO_EBITDA_MAX = Decimal("3.0")  # policy 2.3
LARGEST_CUSTOMER_EDD_ABOVE = Decimal("40")  # policy 3.2: percent of revenue; above this, enhanced due diligence


def quick_ratio(current_assets: Decimal, inventories: Decimal, current_liabilities: Decimal) -> Decimal:
    """(current assets - inventories) / current liabilities, rounded to two places."""
    if current_liabilities <= 0:
        raise ValueError("current liabilities must be positive")
    return ((current_assets - inventories) / current_liabilities).quantize(TWO_DP, rounding=ROUND_HALF_UP)


def current_ratio(current_assets: Decimal, current_liabilities: Decimal) -> Decimal:
    if current_liabilities <= 0:
        raise ValueError("current liabilities must be positive")
    return (current_assets / current_liabilities).quantize(TWO_DP, rounding=ROUND_HALF_UP)


def liquidity_findings(quick: Decimal, current: Decimal, net_debt_to_ebitda: Decimal) -> list[str]:
    """Plain-Python policy checks. An empty list means every liquidity rule in sections 2.1 to 2.3 passes."""
    findings: list[str] = []
    if quick < QUICK_RATIO_MIN:
        findings.append(f"quick ratio {quick} is below the {QUICK_RATIO_MIN} minimum (policy 2.1)")
    if current < CURRENT_RATIO_PROHIBITED_BELOW:
        findings.append(f"current ratio {current} is below {CURRENT_RATIO_PROHIBITED_BELOW}: prohibited (policy 2.2)")
    elif current < CURRENT_RATIO_STANDARD:
        findings.append(f"current ratio {current} needs a Risk Committee exception (policy 2.2)")
    if net_debt_to_ebitda > NET_DEBT_TO_EBITDA_MAX:
        findings.append(f"net debt to EBITDA {net_debt_to_ebitda} is above {NET_DEBT_TO_EBITDA_MAX} (policy 2.3)")
    return findings


def concentration_finding(largest_customer_percent: Decimal) -> str | None:
    """Policy 3.2: a largest customer above 40 percent of revenue needs enhanced due diligence."""
    if largest_customer_percent > LARGEST_CUSTOMER_EDD_ABOVE:
        return f"largest customer {largest_customer_percent}% is above 40%: enhanced due diligence (policy 3.2)"
    return None
