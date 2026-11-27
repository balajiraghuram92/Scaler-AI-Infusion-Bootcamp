"""Plain-Python statistics for the gate: Wilson interval, 2x2 chi-square, fairness ratio, nearest-rank p99,
Cohen's kappa and a bootstrap interval for kappa. No SciPy, so every number can be checked by hand."""
import math
import random


def wilson_ci(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% interval for a proportion that stays inside 0 to 1, even near 0% or 100%."""
    if n == 0:
        return 0.0, 1.0
    p = successes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    # At 0 or n successes the Wilson bound is exactly 0 or 1 on paper; float rounding can leave it at 0.9999999999999999.
    low = 0.0 if successes == 0 else max(0.0, centre - half)
    high = 1.0 if successes == n else min(1.0, centre + half)
    return low, high


def chi_square_2x2(a_yes: int, a_n: int, b_yes: int, b_n: int) -> tuple[float, float]:
    """Is the favourable-outcome rate different between two groups by more than chance? Returns (chi2, p)."""
    total = a_n + b_n
    if total == 0:
        return 0.0, 1.0
    table = [[a_yes, a_n - a_yes], [b_yes, b_n - b_yes]]
    col = [a_yes + b_yes, total - a_yes - b_yes]
    chi2 = 0.0
    for row, n_row in zip(table, (a_n, b_n)):
        for observed, n_col in zip(row, col):
            expected = n_row * n_col / total
            chi2 += (observed - expected) ** 2 / expected if expected else 0.0
    return chi2, math.erfc(math.sqrt(chi2 / 2))  # exact p-value for 1 degree of freedom


def disparate_impact(a_yes: int, a_n: int, b_yes: int, b_n: int) -> tuple[float, float]:
    """Four-fifths ratio (lower rate / higher rate) and the chi-square p-value.

    Both rates zero means no group was approved at all: no disparity, so the ratio is 1.0.
    """
    if a_n == 0 or b_n == 0:
        raise ValueError("disparate impact needs at least one case in each group")
    rate_a, rate_b = a_yes / a_n, b_yes / b_n
    high = max(rate_a, rate_b)
    ratio = 1.0 if high == 0 else min(rate_a, rate_b) / high
    _, p = chi_square_2x2(a_yes, a_n, b_yes, b_n)
    return ratio, p


def p99(values: list[float]) -> float:
    """Nearest-rank 99th percentile: sort, then take the value 99% of the way up."""
    if not values:
        raise ValueError("p99 needs at least one value")
    s = sorted(values)
    return s[min(len(s) - 1, math.ceil(0.99 * len(s)) - 1)]


def cohen_kappa(a: list[str], b: list[str]) -> float:
    """Agreement beyond chance: (observed - chance) / (1 - chance). 1 is perfect, 0 is no better than luck."""
    n = len(a)
    if n == 0 or n != len(b):
        raise ValueError("kappa needs two non-empty label lists of the same length")
    labels = set(a) | set(b)
    observed = sum(x == y for x, y in zip(a, b)) / n
    chance = sum((a.count(lab) / n) * (b.count(lab) / n) for lab in labels)
    return 1.0 if chance == 1 else (observed - chance) / (1 - chance)


def bootstrap_kappa_ci(a: list[str], b: list[str], n_boot: int = 2000, seed: int = 0) -> tuple[float, float]:
    """Resample the cases with replacement; the middle 95% of the resampled kappas is the interval."""
    rng = random.Random(seed)
    n, values = len(a), []
    for _ in range(n_boot):
        idx = [rng.randrange(n) for _ in range(n)]
        values.append(cohen_kappa([a[i] for i in idx], [b[i] for i in idx]))
    values.sort()
    return values[int(0.025 * n_boot)], values[int(0.975 * n_boot) - 1]
