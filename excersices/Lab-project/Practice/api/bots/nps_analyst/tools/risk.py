"""Revenue at risk, score/comment mismatches and the callback list. Money maths in Python."""

import re
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import pandas as pd

from bots.nps_analyst import config
from bots.nps_analyst.tools.guard import never_raise
from bots.nps_analyst.tools.survey import load_survey, nps_stats
from bots.nps_analyst.tools.themes import tag_themes

LAKH = Decimal(100_000)
CENT = Decimal("0.01")


def to_lakh(inr: Decimal) -> float:
    """Rupees to lakh, rounded half-up to 2 places. Decimal inside; float only at the output."""
    return float((inr / LAKH).quantize(CENT, rounding=ROUND_HALF_UP))


def _breakdown(df: pd.DataFrame, column: str, rate: dict[str, Decimal]) -> list[dict[str, Any]]:
    """Revenue and at-risk per value of `column`, summed in Decimal, largest at-risk first."""
    sums: dict[str, list[Decimal]] = {}
    for row in df.itertuples(index=False):
        revenue = Decimal(int(row.annual_revenue_inr))
        bucket = sums.setdefault(str(getattr(row, column)), [Decimal(0), Decimal(0)])
        bucket[0] += revenue
        bucket[1] += revenue * rate[row.group]
    rows = [
        {column: key, "revenue_lakh": to_lakh(revenue), "at_risk_lakh": to_lakh(at_risk)}
        for key, (revenue, at_risk) in sums.items()
    ]
    return sorted(rows, key=lambda r: -r["at_risk_lakh"])


def validate_rates(rates: dict[str, float]) -> str | None:
    """Return an error message, or None when the churn rates are usable."""
    for key in ("promoter", "passive", "detractor"):
        if key not in rates:
            return f"churn rates need a '{key}' value"
        value = rates[key]
        if not isinstance(value, (int, float)) or not 0 <= float(value) <= 1:
            return f"churn rate '{key}' must be a number between 0 and 1"
    return None


def resolve_rates(churn_rates: dict[str, float] | None) -> tuple[dict[str, float] | None, str | None]:
    """(rates, None) when usable, (None, message) otherwise. None means house defaults."""
    rates = churn_rates if churn_rates is not None else config.CHURN_SCENARIOS["house"]
    problem = validate_rates(rates)
    return (None, problem) if problem else (dict(rates), None)


@never_raise
def get_revenue_at_risk(
    churn_rates: dict[str, float] | None = None,
    group_by: str = "product",
    path: str | None = None,
) -> dict[str, Any]:
    """Compute revenue at risk in lakh using exact Decimal arithmetic."""
    if group_by not in config.SEGMENT_COLUMNS:
        return {"error": f"group_by must be one of {config.SEGMENT_COLUMNS}"}
    rates, problem = resolve_rates(churn_rates)
    if problem:
        return {"error": problem}
    df = load_survey(path)
    rate = {group: Decimal(str(value)) for group, value in rates.items()}
    total = sum(
        (Decimal(int(inr)) * rate[group] for inr, group in zip(df["annual_revenue_inr"], df["group"])),
        Decimal(0),
    )
    revenue = sum((Decimal(int(inr)) for inr in df["annual_revenue_inr"]), Decimal(0))
    return {
        "total_at_risk_lakh": to_lakh(total),
        "total_revenue_lakh": to_lakh(revenue),
        "by_segment": _breakdown(df, group_by, rate),
        "by_group": _breakdown(df, "group", rate),
        "assumptions": rates,
    }


@never_raise
def find_score_comment_mismatches(path: str | None = None) -> dict[str, Any]:
    """Flag rows where numeric score strongly disagrees with comment sentiment without mutating data."""
    df = load_survey(path)
    flagged = []
    for row in df.itertuples(index=False):
        tokens = set(re.findall(r"[a-z']+", row.comment.lower()))
        positive = tokens & config.POSITIVE_WORDS
        negative = tokens & config.NEGATIVE_WORDS
        if row.score <= 3 and positive and not negative:
            kind = "low_score_positive_comment"
        elif row.score >= 9 and negative and not positive:
            kind = "high_score_negative_comment"
        else:
            continue
        flagged.append(
            {
                "response_id": row.response_id,
                "score": int(row.score),
                "kind": kind,
                "snippet": row.comment[: config.SNIPPET_CHARS],
            }
        )

    fixed_ids = {f["response_id"] for f in flagged if f["kind"] == "low_score_positive_comment"}
    rescored = df["score"].where(~df["response_id"].isin(fixed_ids), 10)
    return {
        "count": len(flagged),
        "rows": flagged,
        "nps_if_low_scores_meant_10": nps_stats(rescored)["nps"],
        "note": "flagged rows are reported, never silently corrected",
    }


@never_raise
def get_callback_list(limit: int = config.CALLBACK_LIMIT, path: str | None = None) -> dict[str, Any]:
    """Return top `limit` detractors ordered by highest annual revenue."""
    if not isinstance(limit, int) or not 1 <= limit <= 50:
        return {"error": "limit must be an integer between 1 and 50"}
    df = load_survey(path)
    detractors = (
        df[df["group"] == "detractor"]
        .sort_values(["annual_revenue_inr", "response_id"], ascending=[False, True])
        .head(limit)
    )
    rows = []
    for row in detractors.itertuples(index=False):
        themes = tag_themes(row.comment)
        rows.append(
            {
                "response_id": row.response_id,
                "product": row.product,
                "channel": row.channel,
                "annual_revenue_inr": int(row.annual_revenue_inr),
                "reason": themes[0] if themes else "untagged",
                "snippet": row.comment[: config.SNIPPET_CHARS],
            }
        )
    total_inr = sum(r["annual_revenue_inr"] for r in rows)
    return {
        "rows": rows,
        "count": len(rows),
        "total_lakh": to_lakh(Decimal(total_inr)),
    }
