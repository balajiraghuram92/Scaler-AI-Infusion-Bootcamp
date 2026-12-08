"""NPS maths in pandas. Pure functions over the survey CSV; no LLM, no DB."""

import math
from functools import lru_cache
from typing import Any

import pandas as pd

from bots.nps_analyst import config
from bots.nps_analyst.tools.guard import never_raise

REQUIRED_COLUMNS = [
    "response_id",
    "date",
    "month",
    "product",
    "tenure",
    "channel",
    "score",
    "comment",
    "annual_revenue_inr",
]


def _bucket(score: int) -> str:
    if score >= config.PROMOTER_MIN:
        return "promoter"
    if score >= config.PASSIVE_MIN:
        return "passive"
    return "detractor"


def _signed(score: int) -> int:
    """+1 promoter, 0 passive, -1 detractor. NPS is the mean of these times 100."""
    if score >= config.PROMOTER_MIN:
        return 1
    if score >= config.PASSIVE_MIN:
        return 0
    return -1


@lru_cache(maxsize=4)
def _read(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"survey is missing columns: {missing}")
    df["score"] = pd.to_numeric(df["score"], errors="raise")
    bad_scores = ~df["score"].between(0, 10)
    if bad_scores.any():
        raise ValueError(f"{int(bad_scores.sum())} scores are outside 0..10")
    df["annual_revenue_inr"] = pd.to_numeric(df["annual_revenue_inr"], errors="raise")
    df["comment"] = df["comment"].fillna("")
    df["group"] = df["score"].map(_bucket)
    return df


def load_survey(path: str | None = None) -> pd.DataFrame:
    """Cached survey frame with a `group` column. Callers must not mutate it."""
    return _read(path or config.survey_path())


def nps_stats(scores: pd.Series) -> dict[str, Any]:
    """Compute NPS breakdown and 95% margin of error from a Series of 0..10 scores."""
    n = int(scores.size)
    if n == 0:
        return {"n": 0, "nps": None, "moe_95": None, "low_sample": True}
    values = scores.map(_signed)
    moe = None
    if n > 1:
        moe = config.Z_95 * float(values.std(ddof=1)) / math.sqrt(n) * 100
    return {
        "n": n,
        "promoters": int((values == 1).sum()),
        "passives": int((values == 0).sum()),
        "detractors": int((values == -1).sum()),
        "promoter_pct": round(float((values == 1).mean()) * 100, 1),
        "detractor_pct": round(float((values == -1).mean()) * 100, 1),
        "nps": round(float(values.mean()) * 100, 1),
        "moe_95": round(moe, 1) if moe is not None else None,
        "low_sample": n < config.LOW_SAMPLE,
    }


@never_raise
def get_nps_overview(path: str | None = None) -> dict[str, Any]:
    """Return overall NPS stats, monthly trend list, and first-to-last month delta."""
    df = load_survey(path)
    overall = nps_stats(df["score"])
    monthly = []
    for month, group in df.groupby("month"):
        monthly.append({"month": str(month), **nps_stats(group["score"])})
    change = None
    if monthly and monthly[0]["nps"] is not None and monthly[-1]["nps"] is not None:
        change = round(monthly[-1]["nps"] - monthly[0]["nps"], 1)
    return {**overall, "monthly": monthly, "change_first_to_last": change}


@never_raise
def get_nps_by_segment(
    column: str,
    month: str | None = None,
    path: str | None = None,
) -> dict[str, Any]:
    """Slice NPS by `column` (optionally filtered to `month`), sorted worst-first."""
    if column not in config.SEGMENT_COLUMNS:
        return {"error": f"column must be one of {config.SEGMENT_COLUMNS}"}
    df = load_survey(path)
    if month is not None:
        df = df[df["month"] == month]
        if df.empty:
            return {"error": f"no answers for month {month}"}
    rows = []
    for key, group in df.groupby(column):
        rows.append({column: str(key), **nps_stats(group["score"])})
    rows.sort(key=lambda r: r["nps"])
    return {
        "column": column,
        "month": month,
        "segments": rows,
        "note": "segments with low_sample=true must not be called best or worst",
    }
