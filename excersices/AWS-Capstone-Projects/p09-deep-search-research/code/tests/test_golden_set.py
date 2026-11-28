"""Golden set (fictional, offline): every expected fact passes the number guard when cited from two domains,
and a figure found in one domain only is withheld. The set is a fixture: it is measured against, not trusted."""
import json
from pathlib import Path

import pytest

from app.checks.numbers import check_memo
from app.schemas import Source

GOLDEN = json.loads((Path(__file__).parent / "fixtures" / "golden_set.json").read_text(encoding="utf-8"))
ITEMS = GOLDEN["items"]


def _sources(item: dict) -> list[Source]:
    return [Source(**row) for row in item["sources"]]


def _cites_containing(sources: list[Source], figure: str) -> str:
    from app.checks.numbers import numbers_in

    return "".join(f"[{s.id}]" for s in sources if figure in numbers_in(s.text))


def test_the_first_golden_set_has_at_least_ten_questions_with_facts():
    assert len(ITEMS) >= 10
    assert all(item["question"].strip() and item["expected_facts"] for item in ITEMS)


@pytest.mark.parametrize("item", ITEMS, ids=[item["id"] for item in ITEMS])
def test_every_expected_fact_passes_the_guard_with_two_domains(item):
    from app.checks.numbers import normalize_number

    sources = _sources(item)
    for fact in item["expected_facts"]:
        figure = normalize_number(fact)
        cites = _cites_containing(sources, figure)
        assert cites.count("[S") >= 2  # the figure is in at least two sources
        sentence = f"The report gives {fact} {cites}."
        check = check_memo(sentence, sources)
        assert check.kept == [sentence], (item["id"], fact, check.withheld)


@pytest.mark.parametrize(
    "item", [item for item in ITEMS if item["single_source_facts"]], ids=lambda i: i["id"]
)
def test_a_figure_from_one_domain_only_is_withheld(item):
    from app.checks.numbers import normalize_number

    sources = _sources(item)
    for fact in item["single_source_facts"]:
        cites = _cites_containing(sources, normalize_number(fact))
        sentence = f"The report gives {fact} {cites}."
        check = check_memo(sentence, sources)
        assert check.kept == [] and check.withheld[0].reason == "needs_two_domains"
