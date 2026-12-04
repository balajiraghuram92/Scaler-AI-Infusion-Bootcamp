"""NPS maths in pandas. Pure functions over the survey CSV; no LLM, no DB."""

from functools import lru_cache

import pandas as pd

from app import config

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
