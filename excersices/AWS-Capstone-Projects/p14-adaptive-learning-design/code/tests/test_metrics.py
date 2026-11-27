"""Phase 11: the P99 rule, the alert thresholds on a snapshot, and the /metrics route (reviewer only)."""

from app.metrics import ALERT_RULES, evaluate, p99


def _snap(**overrides):
    base = {
        "content_cache": {"hit_ratio": 0.99, "lookups": 1000},
        "queue_depth": 0,
        "latency_samples": 1000,
        "p99_ms": 120.0,
        "breakers": {"primary": "closed"},
        "cap": {"spent_paise": 100, "reserved_paise": 0, "cap_paise": 50_000},
        "counters": {"requests": 1000, "http_5xx": 0},
    }
    base.update(overrides)
    return base


def test_p99_is_nearest_rank():
    assert p99([]) == 0.0
    assert p99(list(range(1, 101))) == 99  # the 99th of 100 values


def test_a_healthy_snapshot_fires_no_alerts():
    assert evaluate(_snap()) == []


def test_each_threshold_fires_on_its_own_rule():
    assert [a["name"] for a in evaluate(_snap(content_cache={"hit_ratio": 0.90, "lookups": 1000}))] == [
        "content_hit_ratio_below_floor"
    ]
    assert evaluate(_snap(queue_depth=501))[0]["name"] == "queue_depth_high"
    assert evaluate(_snap(p99_ms=501.0))[0]["severity"] == "critical"
    assert evaluate(_snap(breakers={"primary": "open"}))[0]["name"] == "breaker_open"
    near = {"spent_paise": 45_000, "reserved_paise": 0, "cap_paise": 50_000}
    assert evaluate(_snap(cap=near))[0]["name"] == "daily_cap_near_limit"
    assert evaluate(_snap(counters={"requests": 1000, "http_5xx": 20}))[0]["name"] == "http_5xx_over_1_percent"


def test_small_samples_do_not_alert():
    assert evaluate(_snap(content_cache={"hit_ratio": 0.0, "lookups": 10})) == []


def test_critical_alerts_come_first():
    names = [a["severity"] for a in evaluate(_snap(queue_depth=900, p99_ms=600.0))]
    assert names == ["critical", "warning"]
    assert len(ALERT_RULES) == 6


async def test_metrics_route_needs_a_reviewer_and_reports_alerts(client):
    denied = await client.get("/metrics", headers={"X-Reviewer-Id": "someone-else"})
    assert denied.status_code == 403
    from tests.helpers import REVIEWER_HEADERS

    ok = await client.get("/metrics", headers=REVIEWER_HEADERS)
    assert ok.status_code == 200
    body = ok.json()
    assert "content_cache" in body and isinstance(body["alerts"], list)
