"""Thresholds and environment readers for NPS analyst. No env access at import time."""

import os

PROMOTER_MIN = 9   # 9-10 = promoter
PASSIVE_MIN = 7    # 7-8 = passive; 0-6 = detractor
LOW_SAMPLE = 30    # groups below 30 responses are flagged low_sample
Z_95 = 1.96        # 95% confidence z-score for margin of error


def survey_path() -> str:
    """Return path to the survey CSV from NPS_SURVEY_PATH. Fail fast if unset."""
    value = (os.getenv("NPS_SURVEY_PATH") or "").strip()
    if not value:
        raise ValueError("NPS_SURVEY_PATH is not set; point it at the survey CSV")
    return value


def database_url() -> str:
    """Return SQLAlchemy URL from DATABASE_URL. Fail fast if unset."""
    value = (os.getenv("DATABASE_URL") or "").strip()
    if not value:
        raise ValueError("DATABASE_URL is not set; use sqlite:///... for local runs")
    return value
