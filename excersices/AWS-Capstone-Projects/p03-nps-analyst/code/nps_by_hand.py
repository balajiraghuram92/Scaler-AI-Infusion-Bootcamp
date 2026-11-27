"""M0: NPS in plain pandas. No LLM, no app code, so the number can be checked by eye.

Run from code/: python nps_by_hand.py path/to/nps_survey.csv   (or set NPS_SURVEY_PATH)
Expected on the course file: Overall NPS +18.5 (268 promoters, 175 passives, 157 detractors).
Expected on the fictional fixture: Overall NPS +7.5 on 40 answers.
"""

import os
import sys

import pandas as pd


def nps(scores: pd.Series) -> float:
    promoters = (scores >= 9).mean()     # share of 9 and 10
    detractors = (scores <= 6).mean()    # share of 0 to 6; 7 and 8 are passives and add nothing
    return round((promoters - detractors) * 100, 1)


def main(argv: list[str]) -> None:
    path = argv[0] if argv else os.getenv("NPS_SURVEY_PATH", "")
    if not path:
        raise SystemExit("Pass the CSV path or set NPS_SURVEY_PATH")
    df = pd.read_csv(path)
    print(f"Overall NPS {nps(df['score']):+.1f} on {len(df)} answers")
    for month, group in df.groupby("month"):
        print(f"{month} NPS {nps(group['score']):+.1f} on {len(group)} answers")


if __name__ == "__main__":
    main(sys.argv[1:])
