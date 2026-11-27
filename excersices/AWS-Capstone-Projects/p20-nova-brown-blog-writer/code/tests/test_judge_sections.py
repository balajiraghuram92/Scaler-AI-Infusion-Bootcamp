"""Per-section judging (27 Nov pass): the outline parser and the pass rate over sections. Offline."""

from __future__ import annotations

import asyncio

from app.evals.dataset import load_samples
from app.evals.judge import pass_rate, section_verdicts, split_sections
from tests.fakes import FIXTURES, scripted_llm


def test_split_sections_cuts_at_level_two_headings_and_keeps_the_intro():
    article = "Intro line\n\n## One\nA\n\n## Two\nB"
    assert split_sections(article) == ["Intro line", "## One\nA", "## Two\nB"]


def test_article_without_headings_is_one_section():
    assert split_sections("Just a paragraph.") == ["Just a paragraph."]


def test_each_section_gets_its_own_verdict_in_order():
    sample = load_samples(str(FIXTURES / "eval_samples.json"))[3]
    llm = scripted_llm(['{"passed": true, "reason": "ok"}', '{"passed": false, "reason": "missing a point"}'])
    verdicts = asyncio.run(section_verdicts("user_intent", "## One\nA\n## Two\nB", sample, llm))
    assert [verdict.passed for verdict in verdicts] == [True, False]


def test_pass_rate_counts_sections_not_articles():
    # One article with two sections: one pass and one fail is 0.5. Per-article judging would have made one call.
    sample = load_samples(str(FIXTURES / "eval_samples.json"))[3]
    llm = scripted_llm(['{"passed": true}', '{"passed": false}'])
    rate = asyncio.run(pass_rate("user_intent", [("## One\nA\n## Two\nB", sample)], llm))
    assert rate == 0.5
