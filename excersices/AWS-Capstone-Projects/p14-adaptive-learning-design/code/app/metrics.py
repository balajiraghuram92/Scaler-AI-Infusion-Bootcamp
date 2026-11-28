"""Monitoring: a latency window, request counters, a snapshot for GET /metrics, and alert rules.

Thresholds come from the site's monitoring table: cache hit ratio, queue depth, P99, error rate and
Redis-style saturation (here: the daily LLM cap). The queue-depth threshold is an assumption to tune.
Grafana or Datadog dashboards are out of scope for the reference build (DESIGN section 12).
"""

import math
import threading
from collections import deque
from collections.abc import Callable
from typing import Any

from app.counters import Counters

MIN_SAMPLES = 100  # rates and percentiles are noise below this many observations
HIT_RATIO_FLOOR = 0.95
QUEUE_DEPTH_LIMIT = 500  # assumption
P99_LIMIT_MS = 500.0
ERROR_RATE_LIMIT = 0.01
CAP_WARN_FRACTION = 0.9


def p99(samples: list[float]) -> float:
    """Nearest-rank 99th percentile. Returns 0.0 for no samples."""
    if not samples:
        return 0.0
    ordered = sorted(samples)
    return ordered[max(0, math.ceil(0.99 * len(ordered)) - 1)]


class LatencyWindow:
    def __init__(self, maxlen: int = 5000) -> None:
        self._lock = threading.Lock()
        self._values: deque[float] = deque(maxlen=maxlen)

    def observe(self, ms: float) -> None:
        with self._lock:
            self._values.append(ms)

    def samples(self) -> list[float]:
        with self._lock:
            return list(self._values)


class Telemetry:
    def __init__(self) -> None:
        self.latency = LatencyWindow()
        self.counters = Counters()  # "requests", "http_5xx", plus the gateway and adaptive counters


def build_snapshot(container: Any) -> dict[str, Any]:
    """Read the live objects on the container. Duck-typed so this module does not import the container."""
    contents = container.lesson_service.contents
    pointers = container.lesson_service.pointers
    spent, reserved = container.generator.cap.totals()
    return {
        "content_cache": {"hit_ratio": contents.hit_ratio(), "lookups": contents.hits + contents.misses},
        "pointer_cache": {"hit_ratio": pointers.hit_ratio(), "lookups": pointers.hits + pointers.misses},
        "queue_depth": container.job_queue.depth(),
        "p99_ms": p99(container.telemetry.latency.samples()),
        "latency_samples": len(container.telemetry.latency.samples()),
        "breakers": {n: p.breaker.state for n, p in container.gateway.providers.items()},
        "cap": {
            "spent_paise": spent,
            "reserved_paise": reserved,
            "cap_paise": container.settings.daily_cap_paise,
        },
        "counters": container.telemetry.counters.snapshot(),
    }


def _error_rate(snap: dict[str, Any]) -> tuple[int, float]:
    requests = snap["counters"].get("requests", 0)
    return requests, (snap["counters"].get("http_5xx", 0) / requests if requests else 0.0)


ALERT_RULES: tuple[tuple[str, str, Callable[[dict[str, Any]], bool], str], ...] = (
    (
        "content_hit_ratio_below_floor", "critical",
        lambda s: s["content_cache"]["lookups"] >= MIN_SAMPLES and s["content_cache"]["hit_ratio"] < HIT_RATIO_FLOOR,
        "Content cache hit ratio is below 95%: more learners are reading from PostgreSQL.",
    ),
    (
        "queue_depth_high", "warning",
        lambda s: s["queue_depth"] > QUEUE_DEPTH_LIMIT,
        "Generation queue is growing: workers cannot keep up. Scale out the workers.",
    ),
    (
        "p99_over_500ms", "critical",
        lambda s: s["latency_samples"] >= MIN_SAMPLES and s["p99_ms"] > P99_LIMIT_MS,
        "P99 request latency is over 500 ms.",
    ),
    (
        "breaker_open", "warning",
        lambda s: any(state == "open" for state in s["breakers"].values()),
        "A provider breaker is open: fallbacks are active.",
    ),
    (
        "daily_cap_near_limit", "warning",
        lambda s: (s["cap"]["spent_paise"] + s["cap"]["reserved_paise"]) >= CAP_WARN_FRACTION * s["cap"]["cap_paise"],
        "Today's LLM spend is at 90% of the cap.",
    ),
    (
        "http_5xx_over_1_percent", "critical",
        lambda s: _error_rate(s)[0] >= MIN_SAMPLES and _error_rate(s)[1] > ERROR_RATE_LIMIT,
        "More than 1% of requests return HTTP 5xx.",
    ),
)


def evaluate(snap: dict[str, Any]) -> list[dict[str, str]]:
    """Return the alerts that fire for this snapshot, most severe first."""
    fired = [
        {"name": name, "severity": severity, "message": message}
        for name, severity, check, message in ALERT_RULES
        if check(snap)
    ]
    return sorted(fired, key=lambda a: a["severity"] != "critical")
