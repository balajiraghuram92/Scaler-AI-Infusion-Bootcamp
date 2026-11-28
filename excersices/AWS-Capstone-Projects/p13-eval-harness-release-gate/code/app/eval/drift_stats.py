"""Distribution drift maths, offline: PSI with its noise floor, two-sample KS and Mann-Whitney.
Not wired into the gate yet: it needs production traffic (DESIGN section 9, Phase 10). The tests run it on synthetic samples."""
import math


def psi(baseline: list[float], current: list[float], edges: list[float]) -> float:
    """Population Stability Index over fixed buckets: sum of (cur% - base%) * ln(cur% / base%)."""
    def shares(xs: list[float]) -> list[float]:
        counts = [0] * (len(edges) + 1)
        for x in xs:
            counts[sum(x >= e for e in edges)] += 1  # bucket index = number of edges passed
        return [max(c / len(xs), 1e-4) for c in counts]  # floor avoids log(0)

    b, c = shares(baseline), shares(current)
    return sum((ci - bi) * math.log(ci / bi) for bi, ci in zip(b, c))


def psi_noise_floor(n: int, m: int, n_buckets: int) -> float:
    """Average PSI from sampling noise alone, with no real drift."""
    return (1 / n + 1 / m) * (n_buckets - 1)


def psi_level(value: float) -> str:
    return "stable" if value < 0.10 else "WATCH" if value < 0.25 else "ACT"


def _kolmogorov_p(lam: float) -> float:
    """Kolmogorov distribution tail. The alternating series is slow to converge for small lam, so use the
    complementary series there. The earlier single formula returned p = 0 when D = 0 (identical samples)."""
    if lam <= 0:
        return 1.0
    if lam < 1.18:
        s = sum(math.exp(-((2 * k - 1) ** 2) * math.pi**2 / (8 * lam * lam)) for k in range(1, 101))
        return min(1.0, max(0.0, 1 - math.sqrt(2 * math.pi) / lam * s))
    return min(1.0, max(0.0, 2 * sum((-1) ** (k - 1) * math.exp(-2 * k * k * lam * lam) for k in range(1, 101))))


def ks_2samp(a: list[float], b: list[float]) -> tuple[float, float]:
    """Two-sample Kolmogorov-Smirnov: D is the largest gap between the two cumulative curves. Returns (D, p)."""
    a, b = sorted(a), sorted(b)
    i = j = 0
    d = 0.0
    while i < len(a) and j < len(b):
        x = min(a[i], b[j])
        while i < len(a) and a[i] == x:
            i += 1
        while j < len(b) and b[j] == x:
            j += 1
        d = max(d, abs(i / len(a) - j / len(b)))
    en = math.sqrt(len(a) * len(b) / (len(a) + len(b)))
    return d, _kolmogorov_p((en + 0.12 + 0.11 / en) * d)


def mann_whitney(a: list[float], b: list[float]) -> tuple[float, float]:
    """Rank all values together; if one sample's ranks are systematically higher, it has shifted.
    Returns (U, two-sided p) using the normal approximation without a tie correction, so p is slightly conservative."""
    pooled = sorted((v, g) for g, xs in ((0, a), (1, b)) for v in xs)
    ranks, k = [0.0] * len(pooled), 0
    while k < len(pooled):  # tied values share the average of their ranks
        end = k
        while end + 1 < len(pooled) and pooled[end + 1][0] == pooled[k][0]:
            end += 1
        for t in range(k, end + 1):
            ranks[t] = (k + end) / 2 + 1
        k = end + 1
    r_a = sum(r for r, (_, g) in zip(ranks, pooled) if g == 0)
    n1, n2 = len(a), len(b)
    u = r_a - n1 * (n1 + 1) / 2
    z = (u - n1 * n2 / 2) / math.sqrt(n1 * n2 * (n1 + n2 + 1) / 12)
    return u, math.erfc(abs(z) / math.sqrt(2))
