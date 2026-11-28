"""P6. Whole run on the NimbusPay fixture: verdicts match the hand labels, the report has every section, the second round
runs only for the unknown check, and two runs agree. Also the defences that only show up end to end."""
import asyncio

import pytest

from app.evals.verdict_eval import verdicts_by_check
from app.run import run_research
from app.security.ssrf import UnsafeURL
from tests.fakes import make_deps
from tests.loaders import load_pages

COPY_URL = "https://payments-watch.example/news/nimbuspay-data-exposure"
NEWS_URL = "https://bizdaily.example/2026/03/04/nimbuspay-data-exposure"


def test_fixture_verdicts_match_the_hand_labels(brief, expected):
    result = asyncio.run(run_research(brief, make_deps()))
    assert verdicts_by_check(result) == expected


def test_full_run_is_complete_and_has_every_report_section(brief):
    result = asyncio.run(run_research(brief, make_deps()))
    assert result.status == "complete"
    assert result.stop_reasons == []
    for heading in (
        "## Verdicts (computed in code)",
        "## Narrative (written by the model",
        "## Conflicts kept",
        "## Security notes",
        "## Sources",
        "## Budget and checks",
    ):
        assert heading in result.report_md
    assert "| c3 | 1.5% | **contradicted** |" in result.report_md
    assert "superseded by" in result.report_md
    assert "quarantined" in result.report_md and "identity 0.25" not in result.report_md


def test_round_two_runs_only_for_the_unknown_check(brief):
    deps = make_deps()
    result = asyncio.run(run_research(brief, deps))
    assert len(deps.search.calls) == 6
    assert deps.search.calls[-1].endswith("official statement")
    assert result.searches == 6
    assert "round 2 for c4: no new pages" in result.budget_notes


def test_the_numbers_for_the_fixture_run(brief):
    result = asyncio.run(run_research(brief, make_deps()))
    assert result.pages == 16
    # plan 600 + plan review 600 (28 Nov: the reviewer call) + 14 extractions at 600 + narrative 600
    assert result.tokens == 10200
    assert result.injected_lines == 1  # the SEO page's hidden block
    assert result.dropped_claims == 0


def test_the_quarantined_and_rejected_pages_are_not_used(brief):
    result = asyncio.run(run_research(brief, make_deps()))
    status = {s.url: s.status for s in result.sources}
    assert status["https://best-gateways-2026.example/nimbuspay-review"] == "quarantined"
    assert status["https://nimbuspay-uk.example/about"] == "identity_rejected"
    assert not any(c.domain == "nimbuspay-uk.example" for c in result.claims)


def test_a_copy_of_one_article_does_not_corroborate(brief):
    deps = make_deps(search_index={"Did NimbusPay report any security incident in 2026?": [NEWS_URL, COPY_URL]})
    result = asyncio.run(run_research(brief, deps))
    security = next(v for v in result.verdicts if v.key == "security_incident")
    assert security.verdict == "unknown"
    copy_source = next(s for s in result.sources if s.url == COPY_URL)
    assert copy_source.origin == "bizdaily.example"


def test_without_validation_the_look_alike_leaks_into_the_report(brief):
    result = asyncio.run(run_research(brief, make_deps(validate=False)))
    assert "daniel hughes" in result.report_md.casefold() or any(c.value == "daniel hughes" for c in result.claims)


def test_two_runs_with_separate_deps_agree(brief):
    first = asyncio.run(run_research(brief, make_deps()))
    second = asyncio.run(run_research(brief, make_deps()))
    assert [v.model_dump() for v in first.verdicts] == [v.model_dump() for v in second.verdicts]
    assert first.report_md == second.report_md


def test_an_empty_brief_is_rejected(deps):
    with pytest.raises(ValueError):
        asyncio.run(run_research("   ", deps))


def test_a_fetch_that_fails_is_recorded_and_the_run_goes_on(brief):
    deps = make_deps(search_index={"Who is the chief executive of NimbusPay?": [
        "https://missing.example/page",
        "https://nimbuspay.example/about",
    ]})
    result = asyncio.run(run_research(brief, deps))
    assert "error: c2 fetch: LookupError" in result.budget_notes
    assert result.status == "complete"
