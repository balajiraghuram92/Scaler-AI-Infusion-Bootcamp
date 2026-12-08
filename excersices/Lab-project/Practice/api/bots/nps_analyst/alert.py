"""Alert level and churn risk verdict from numbers in Python. The writer only phrases them."""

from bots.nps_analyst import config
from bots.nps_analyst.schemas import Alert


def compute_alert(
    overall_nps: float | None,
    change_first_to_last: float | None,
    latest_month_nps: float | None,
) -> Alert:
    """Compute RED/AMBER/GREEN alert level and human-readable reasons from deterministic NPS figures."""
    if overall_nps is None or latest_month_nps is None:
        return Alert(level="RED", reasons=["no survey answers to score"])

    change = change_first_to_last if change_first_to_last is not None else 0.0
    red: list[str] = []
    amber: list[str] = []

    if latest_month_nps < config.ALERT_LATEST_RED_BELOW:
        red.append(f"latest month NPS is {latest_month_nps:+.1f}")
    if change <= config.ALERT_DROP_RED:
        red.append(f"NPS fell {abs(change):.1f} points from first to latest month")
    elif change <= config.ALERT_DROP_AMBER:
        amber.append(f"NPS fell {abs(change):.1f} points from first to latest month")
    if overall_nps < config.ALERT_OVERALL_AMBER_BELOW:
        amber.append(f"overall NPS {overall_nps:+.1f} is below +{config.ALERT_OVERALL_AMBER_BELOW:.0f}")

    if red:
        return Alert(level="RED", reasons=red + amber)
    if amber:
        return Alert(level="AMBER", reasons=amber)
    return Alert(level="GREEN", reasons=["no alert rule fired"])


def churn_verdict(at_risk_lakh: float, revenue_lakh: float) -> str:
    """Return HIGH, MEDIUM, or LOW from the share of total revenue at risk."""
    if revenue_lakh <= 0:
        return "LOW"
    share = at_risk_lakh / revenue_lakh
    if share >= config.RISK_SHARE_HIGH:
        return "HIGH"
    if share >= config.RISK_SHARE_MEDIUM:
        return "MEDIUM"
    return "LOW"
