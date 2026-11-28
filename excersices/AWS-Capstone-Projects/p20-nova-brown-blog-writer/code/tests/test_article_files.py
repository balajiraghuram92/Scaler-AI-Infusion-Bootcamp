"""The file hand-off: research.md, article_000.md and article.md are written to the article folder. Offline. Phase 5."""

from __future__ import annotations

import asyncio

from app.graph import run_blog
from tests.fakes import DRAFT_CITED, PLAN_1, PLAN_2, PLAN_3, REVIEW_PASS, TOPIC, load_brief, make_deps


def test_a_passing_run_leaves_research_draft_and_article_on_disk(tmp_path):
    deps, _, _ = make_deps(
        [PLAN_1, PLAN_2, PLAN_3, DRAFT_CITED, REVIEW_PASS], article_dir=tmp_path
    )

    result = asyncio.run(run_blog(deps, TOPIC, load_brief()))

    assert result.status == "passed"
    assert sorted(path.name for path in tmp_path.iterdir()) == [
        ".nova",  # the 27 Nov run folder (one round_NN.json per Nova round, see test_nova_dir.py)
        "article.md",
        "article_000.md",
        "research.md",
    ]
    article = (tmp_path / "article.md").read_text(encoding="utf-8")
    assert "[S1]" not in article and "[1]" in article and "[2]" in article, "inline markers are numbered"
    entries = article.split("## References")[1].strip().splitlines()
    assert [entry[:3] for entry in entries] == ["1. ", "2. "], "one numbered entry per cited source"
    assert article.split("## References")[0].rstrip() == DRAFT_CITED.replace("[S1]", "[1]").replace("[S2]", "[2]")
    assert "<details>" in (tmp_path / "research.md").read_text(encoding="utf-8")


def test_no_sources_means_no_research_or_article_file(tmp_path):
    from tests.fakes import FakeSearch, load_hits

    untrusted_only = FakeSearch(load_hits()[3:5])
    deps, _, _ = make_deps([PLAN_1, PLAN_2, PLAN_3], search=untrusted_only, article_dir=tmp_path)

    result = asyncio.run(run_blog(deps, TOPIC, load_brief()))

    assert result.status == "no_sources"
    # Only the 27 Nov run folder may exist: the rounds ran and are recorded, but no research or article file is written.
    assert sorted(path.name for path in tmp_path.iterdir()) == [".nova"]
