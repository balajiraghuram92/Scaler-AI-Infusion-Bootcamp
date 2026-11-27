"""Forgetting curve for episodic notes (site 2.8): retention falls with age, and each recall doubles stability.

    stability  = BASE_STABILITY_DAYS * 2 ** recalls
    retention  = exp(-age_days / stability)

BASE_STABILITY_DAYS = 7 is a house assumption, not a measured value (DESIGN open question 14).
"""

import math

BASE_STABILITY_DAYS = 7.0


def stability(recalls: int, base_days: float = BASE_STABILITY_DAYS) -> float:
    """Days until retention falls to 1/e with no further recall. Each recall doubles it."""
    if recalls < 0:
        raise ValueError("recalls cannot be negative")
    if base_days <= 0:
        raise ValueError("base_days must be above zero")
    return base_days * 2 ** recalls


def retention(age_days: float, recalls: int = 0, base_days: float = BASE_STABILITY_DAYS) -> float:
    """Share of the note still retrievable: 1.0 on the day it is written, lower as it ages."""
    if age_days < 0:
        raise ValueError("age_days cannot be negative")
    return math.exp(-age_days / stability(recalls, base_days))
