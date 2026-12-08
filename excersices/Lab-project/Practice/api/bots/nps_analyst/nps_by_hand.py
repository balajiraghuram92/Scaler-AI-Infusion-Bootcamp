"""M0: NPS in plain pandas. No LLM, no app code, so numbers can be checked by eye.

Run from p03-nps-analyst/: python nps_by_hand.py tests/fixtures/nps_survey_fictional.csv
"""

import os
import sys

import pandas as pd


def nps(scores: pd.Series) -> float:
    """Compute NPS score rounded to one decimal place."""
    promoters = (scores >= 9).mean()     # share of 9 and 10
    detractors = (scores <= 6).mean()    # share of 0 to 6; 7 and 8 are passives
    return round((promoters - detractors) * 100, 1)


def main(argv: list[str]) -> None:
    """Print overall and monthly NPS directly from the survey CSV."""
    path = argv[0] if argv else os.getenv("NPS_SURVEY_PATH", "")
    if not path:
        raise SystemExit("Pass the CSV path or set NPS_SURVEY_PATH")
    df = pd.read_csv(path)
    print(f"Overall NPS {nps(df['score']):+.1f} on {len(df)} answers")
    for month, group in df.groupby("month"):
        print(f"{month} NPS {nps(group['score']):+.1f} on {len(group)} answers")


if __name__ == "__main__":
    main(sys.argv[1:])
