"""One whole run on the fictional Harbourline fixture, offline."""
from app.run import run_research
from tests.fakes import make_deps


def test_fixture_run_admits_three_sources_and_withholds_four_sentences(search_hits, scripted, question):
    deps, _ = make_deps([scripted["plan_two"], scripted["memo"]], search_hits)

    result = run_research(question, deps)

    assert [source.id for source in result.sources] == ["S1", "S2", "S3"]
    assert "**Status:** complete" in result.memo
    assert "Harbourline Payments guided to Q3 revenue of $412 million" in result.memo
    assert sorted(item.reason for item in result.withheld) == ["needs_two_domains"] * 3 + ["not_in_sources"]
    assert "390" not in result.memo
    assert "405" not in result.memo
    assert "undated 1" in result.memo
    assert "stale 1" in result.memo


def test_no_fresh_sources_ends_the_run_without_a_memo_draft(search_hits, scripted, question):
    stale_only = search_hits[4:5]  # the 2024 article
    deps, _ = make_deps([scripted["plan_two"]], stale_only)

    result = run_research(question, deps)

    assert result.sources == []
    assert "no usable sources were found" in result.memo
