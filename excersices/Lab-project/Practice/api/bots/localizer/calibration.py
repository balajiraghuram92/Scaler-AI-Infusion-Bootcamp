"""Judge-vs-linguist calibration: exact and within-one agreement, and quadratic-weighted Cohen's kappa (plain Python)."""

from collections.abc import Sequence

SCALE = 5


def _check_pair(judge: Sequence[int], linguist: Sequence[int]) -> None:
    if len(judge) != len(linguist) or not judge:
        raise ValueError("judge and linguist must be non-empty and the same length")
    for rating in (*judge, *linguist):
        if not 1 <= rating <= SCALE:
            raise ValueError(f"ratings must be 1-{SCALE}, got {rating}")


def agreement(judge: Sequence[int], linguist: Sequence[int]) -> dict[str, float]:
    """Share of items where the judge matches the linguist exactly, and within one point."""
    _check_pair(judge, linguist)
    n = len(judge)
    exact = sum(j == l for j, l in zip(judge, linguist, strict=True)) / n
    within_one = sum(abs(j - l) <= 1 for j, l in zip(judge, linguist, strict=True)) / n
    return {"exact": exact, "within_1": within_one}


def cohens_kappa(judge: Sequence[int], linguist: Sequence[int]) -> float:
    """Quadratic-weighted Cohen's kappa on the 1-5 scale. 1.0 is perfect, 0.0 is chance-level."""
    # PATCH-POINT LZ2-b: calibration metric
    _check_pair(judge, linguist)
    n = len(judge)
    observed = [[0] * SCALE for _ in range(SCALE)]
    for j, l in zip(judge, linguist, strict=True):
        observed[j - 1][l - 1] += 1
    judge_marginal = [sum(row) for row in observed]
    linguist_marginal = [sum(observed[i][k] for i in range(SCALE)) for k in range(SCALE)]

    def weight(i: int, k: int) -> float:
        return ((i - k) / (SCALE - 1)) ** 2

    numerator = sum(weight(i, k) * observed[i][k] / n for i in range(SCALE) for k in range(SCALE))
    denominator = sum(
        weight(i, k) * judge_marginal[i] * linguist_marginal[k] / (n * n)
        for i in range(SCALE)
        for k in range(SCALE)
    )
    if denominator == 0:
        return 1.0 if numerator == 0 else 0.0
    return 1.0 - numerator / denominator
