"""What-if fixes: 'if we fix theme X, its detractors become passives'. Plain Python."""

from decimal import Decimal
from typing import Any

from bots.nps_analyst import config
from bots.nps_analyst.tools.guard import never_raise
from bots.nps_analyst.tools.risk import resolve_rates, to_lakh
from bots.nps_analyst.tools.survey import load_survey
from bots.nps_analyst.tools.themes import tag_themes


@never_raise
def estimate_fix_impact(
    theme: str,
    churn_rates: dict[str, float] | None = None,
    path: str | None = None,
) -> dict[str, Any]:
    """Estimate NPS lift and revenue saved in lakh if detractors mentioning `theme` move to passive."""
    if theme not in config.THEMES:
        return {"error": f"theme must be one of {sorted(config.THEMES)}"}
    rates, problem = resolve_rates(churn_rates)
    if problem:
        return {"error": problem}
    df = load_survey(path)
    tagged_mask = df["comment"].map(lambda c: theme in tag_themes(c)) & (df["group"] == "detractor")
    tagged = df[tagged_mask]
    k = int(len(tagged))
    n = int(len(df))
    nps_points = round(k / n * 100, 1)
    churn_gap = Decimal(str(rates["detractor"])) - Decimal(str(rates["passive"]))
    revenue = sum((Decimal(int(inr)) for inr in tagged["annual_revenue_inr"]), Decimal(0))
    lakh_saved = to_lakh(revenue * churn_gap)
    return {
        "theme": theme,
        "k": k,
        "n": n,
        "nps_points_gained": nps_points,
        "lakh_saved": lakh_saved,
        "assumptions": rates,
    }


@never_raise
def rank_fixes(churn_rates: dict[str, float] | None = None, path: str | None = None) -> dict[str, Any]:
    """Rank all configured themes both by NPS point gain and by rupees saved."""
    impacts = []
    for theme in config.THEMES:
        result = estimate_fix_impact(theme, churn_rates, path)
        if "error" in result:
            return result
        impacts.append(result)
    by_nps = sorted(impacts, key=lambda r: (-r["nps_points_gained"], r["theme"]))
    by_money = sorted(impacts, key=lambda r: (-r["lakh_saved"], r["theme"]))
    return {"fixes_by_nps": by_nps, "fixes_by_money": by_money}
