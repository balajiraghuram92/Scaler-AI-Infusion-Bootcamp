"""Thresholds, churn scenarios, themes and env readers. No env access at import time."""

import os

PROMOTER_MIN = 9
PASSIVE_MIN = 7
LOW_SAMPLE = 30
Z_95 = 1.96

# Alert thresholds (NPS points). RED beats AMBER; GREEN means no rule fired.
ALERT_LATEST_RED_BELOW = 0.0      # latest month NPS below this -> RED
ALERT_DROP_RED = -20.0            # first-to-last change at or below this -> RED
ALERT_DROP_AMBER = -10.0          # first-to-last change at or below this -> AMBER
ALERT_OVERALL_AMBER_BELOW = 20.0  # overall NPS below this -> AMBER

MAX_WRITER_ATTEMPTS = 2           # writer runs at most twice (one retry after a failed fact check)

# Money verdict for the churn section: share of total revenue at risk. House assumptions (D8), shown in the brief.
# PM decision (28 Nov): reference default (house assumption); learner may change. The cut-offs are not per product.
RISK_SHARE_HIGH = 0.10            # at risk at or above 10% of revenue -> HIGH
RISK_SHARE_MEDIUM = 0.05          # at or above 5% -> MEDIUM, below -> LOW

SEGMENT_COLUMNS = ["month", "product", "channel", "tenure"]

# Churn chance per NPS group. Assumptions live here and in the input card,
# never in an LLM argument.
CHURN_SCENARIOS: dict[str, dict[str, float]] = {
    "house": {"promoter": 0.03, "passive": 0.10, "detractor": 0.25},
    "pessimistic": {"promoter": 0.05, "passive": 0.15, "detractor": 0.35},
}

# Theme -> keywords (matched as lowercase substrings of the comment).
THEMES: dict[str, list[str]] = {
    "login_otp": ["login", "log in", "otp"],
    "fees": ["fee"],
    "queue_wait": ["queue", "wait", "hold"],
    "callback": ["callback", "call back"],
}

# Tokens used only for the score-vs-comment mismatch check (data quality).
POSITIVE_WORDS = {"great", "love", "excellent", "good", "nice", "thanks",
                  "happy", "quick", "easy", "smooth", "helpful", "fast", "simple"}
NEGATIVE_WORDS = {"fail", "fails", "failing", "terrible", "worst", "slow", "long",
                  "hidden", "cannot", "never", "bad", "not", "waited", "wasted", "hold"}

SNIPPET_CHARS = 60
CALLBACK_LIMIT = 10


def survey_path() -> str:
    """Path to the survey CSV, from NPS_SURVEY_PATH. Raises if unset (tools turn this into an error dict)."""
    value = (os.getenv("NPS_SURVEY_PATH") or "").strip()
    if not value:
        raise ValueError("NPS_SURVEY_PATH is not set; point it at the survey CSV")
    return value


def database_url() -> str:
    """SQLAlchemy URL from DATABASE_URL. Fail fast when missing."""
    value = (os.getenv("DATABASE_URL") or "").strip()
    if not value:
        raise ValueError("DATABASE_URL is not set; use sqlite:///... for local runs")
    return value
