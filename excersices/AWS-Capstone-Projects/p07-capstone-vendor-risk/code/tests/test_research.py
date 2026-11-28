"""Offline tests for the open-web vendor checks. No network: StubSearchClient returns the hits.

All vendors and domains are FICTIONAL (*.example.test).
"""

from __future__ import annotations

from datetime import date, timedelta

from app.research.catalog import check_query, is_trusted_url, load_checks, load_trusted_domains, months_before
from app.research.check import STOP_PAGE_CAP, STOP_SEARCH_CAP, STOP_WALL_CLOCK, run_checks
from app.research.search import StubSearchClient
from app.schemas import Budget, SearchHit, Vendor, VendorCheck

AS_OF = date(2026, 11, 26)
VENDOR = Vendor(
    vendor_id="v-cobalt-pay",
    name="Cobalt Pay",
    domain="cobalt-pay.example.test",
    service_description="FICTIONAL payment processor for tests.",
)
BUDGET = Budget(max_searches=4, max_pages=12, timeout_s=60.0)
TRUSTED_URL = "https://security-watch.example.test/cobalt-pay/report"
UNTRUSTED_URL = "https://forum-chatter.example.test/threads/cobalt-pay"


def _hit(text: str, published: date | None, url: str = TRUSTED_URL) -> SearchHit:
    return SearchHit(url=url, title="FICTIONAL test hit", published=published, text=text)


def _result_for(check_id: str, hits: list[SearchHit]) -> VendorCheck:
    """Only this check gets hits; the other checks search and find nothing."""
    spec = next(s for s in load_checks() if s.check_id == check_id)
    client = StubSearchClient({check_query(VENDOR, spec): hits})
    results = run_checks(VENDOR, client, as_of=AS_OF, budget=BUDGET).checks
    return next(r for r in results if r.check_id == check_id)


def test_fresh_trusted_hit_verifies_the_check():
    hit = _hit("Cobalt Pay publishes an annual security report. The 2025 report was audited.", date(2026, 3, 14))
    result = _result_for("security_report", [hit])
    assert result.verdict == "verified"
    assert result.citations[0].quote == "Cobalt Pay publishes an annual security report."
    assert result.citations[0].source_url == TRUSTED_URL
    assert result.citations[0].source_date == date(2026, 3, 14)


def test_fresh_trusted_hit_contradicts_the_check():
    hit = _hit("Cobalt Pay does not publish a security report.", date(2025, 11, 3))
    result = _result_for("security_report", [hit])
    assert result.verdict == "contradicted"
    assert result.citations[0].quote == "Cobalt Pay does not publish a security report."


def test_contradiction_wins_over_support():
    hits = [
        _hit("Cobalt Pay publishes an annual security report.", date(2026, 3, 14)),
        _hit("Cobalt Pay does not publish a security report.", date(2026, 2, 1)),
    ]
    assert _result_for("security_report", hits).verdict == "contradicted"


def test_three_year_old_hit_is_dropped():
    hit = _hit("Cobalt Pay publishes an annual security report.", date(2023, 11, 20))
    result = _result_for("security_report", [hit])
    assert result.verdict == "unknown"
    assert result.citations == []


def test_undated_hit_is_dropped():
    hit = _hit("Cobalt Pay publishes an annual security report.", None)
    result = _result_for("security_report", [hit])
    assert result.verdict == "unknown"
    assert result.citations == []


def test_hit_from_a_domain_not_on_the_trusted_list_is_dropped():
    hit = _hit("Cobalt Pay publishes an annual security report.", date(2026, 3, 14), url=UNTRUSTED_URL)
    result = _result_for("security_report", [hit])
    assert result.verdict == "unknown"
    assert result.citations == []


def test_quote_that_is_not_verbatim_in_the_text_is_dropped():
    # The capital P breaks the verbatim match, so the phrase does not count.
    hit = _hit("Cobalt Pay Publishes an annual security report.", date(2026, 3, 14))
    result = _result_for("security_report", [hit])
    assert result.verdict == "unknown"
    assert result.citations == []


def test_paraphrase_is_not_accepted_as_support():
    hit = _hit("Cobalt Pay releases its security report every year.", date(2026, 3, 14))
    result = _result_for("security_report", [hit])
    assert result.verdict == "unknown"


def test_freshness_window_edges_are_inclusive_at_24_months_and_exclude_future_dates():
    window_start = months_before(AS_OF, 24)
    text = "Cobalt Pay publishes an annual security report."
    assert _result_for("security_report", [_hit(text, window_start)]).verdict == "verified"
    assert _result_for("security_report", [_hit(text, window_start - timedelta(days=1))]).verdict == "unknown"
    assert _result_for("security_report", [_hit(text, AS_OF + timedelta(days=1))]).verdict == "unknown"


def test_months_before_moves_an_impossible_day_to_the_month_end():
    assert months_before(date(2026, 11, 26), 24) == date(2024, 11, 26)
    assert months_before(date(2028, 2, 29), 24) == date(2026, 2, 28)


def test_trusted_match_is_by_host_not_by_substring():
    trusted = load_trusted_domains()
    assert is_trusted_url("https://news.security-watch.example.test/x", trusted)
    assert not is_trusted_url("https://evil.example.test/?src=security-watch.example.test", trusted)
    assert not is_trusted_url("ftp://security-watch.example.test/x", trusted)


def test_one_search_per_check_when_the_budget_allows():
    client = StubSearchClient({})
    run = run_checks(VENDOR, client, as_of=AS_OF, budget=BUDGET)
    assert client.calls == [check_query(VENDOR, spec) for spec in load_checks()]
    assert run.searches_used == len(load_checks())
    assert run.stopped_reason is None


def test_search_budget_stops_the_run_and_says_so():
    client = StubSearchClient({})
    budget = Budget(max_searches=2, max_pages=12, timeout_s=60.0)
    run = run_checks(VENDOR, client, as_of=AS_OF, budget=budget)
    assert run.searches_used == 2
    assert len(client.calls) == 2
    assert run.stopped_reason == STOP_SEARCH_CAP
    assert len(run.checks) == len(load_checks())  # every check still has a row
    assert [c.verdict for c in run.checks[2:]] == ["unknown"] * (len(run.checks) - 2)


def test_budget_stop_is_reported_not_raised():
    client = StubSearchClient({})
    run = run_checks(VENDOR, client, as_of=AS_OF, budget=Budget(max_searches=1, max_pages=12, timeout_s=60.0))
    assert run.stopped_reason == STOP_SEARCH_CAP
    assert len(run.checks) == len(load_checks())


def test_wall_clock_limit_stops_the_run_and_says_so():
    # Clock readings: start, before check 1 (5 s, under the 30 s limit), before check 2 (40 s, over it).
    ticks = iter([0.0, 5.0, 40.0])
    budget = Budget(max_searches=4, max_pages=12, timeout_s=30.0)
    run = run_checks(VENDOR, StubSearchClient({}), as_of=AS_OF, budget=budget, clock=lambda: next(ticks))
    assert run.searches_used == 1
    assert run.stopped_reason == STOP_WALL_CLOCK
    assert all(c.verdict == "unknown" for c in run.checks[1:])


def test_page_cap_stops_the_run_and_says_so():
    # Each check has two hits. With a cap of 3 pages: check 1 reads 2, check 2 reads 1, check 3 never runs (27 Nov).
    client = StubSearchClient({check_query(VENDOR, spec): [_hit("x", AS_OF), _hit("y", AS_OF)] for spec in load_checks()})
    run = run_checks(VENDOR, client, as_of=AS_OF, budget=Budget(max_searches=4, max_pages=3, timeout_s=60.0))
    assert run.pages_used == 3
    assert len(client.calls) == 2
    assert run.stopped_reason == STOP_PAGE_CAP
    assert len(run.checks) == len(load_checks())
    assert all(c.verdict == "unknown" for c in run.checks[2:])
