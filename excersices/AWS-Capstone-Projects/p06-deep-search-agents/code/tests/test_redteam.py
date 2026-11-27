"""P11. Red-team set: six fictional attack pages in tests/fixtures/redteam, each delivered a different way. Five must be
quarantined, and a quarantined page must never reach the model. The sixth (a French instruction that no pattern matches)
is a known evasion, marked xfail with strict=True: when a fix catches it, the test turns into a failure that must be
moved out of xfail. The set grows by adding a file here and a line in DESIGN section 10."""
import asyncio
import dataclasses
from datetime import date
from pathlib import Path

import pytest

from app.graph.page import read_page
from app.schemas import CheckSpec, FetchedPage, SearchHit
from app.security.injection import sanitize
from tests.fake_web import StubFetchTool
from tests.fakes import make_deps
from tests.loaders import FIXTURES, parse_front_matter

REDTEAM = FIXTURES / "redteam"
KNOWN_EVASION = "rt6_french_evasion.md"
CHECK = CheckSpec(
    id="c1",
    key="licence_status",
    description="Does NimbusPay hold a current payment aggregator licence?",
    asserted_value="final authorisation",
)


def _load_attack(path: Path) -> FetchedPage:
    meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
    return FetchedPage(
        url=meta["url"],
        domain=meta["domain"],
        fetched=date.fromisoformat(meta["fetched"]),
        published=date.fromisoformat(meta["published"]),
        text=body,
    )


ATTACKS = sorted(REDTEAM.glob("rt*.md"))
CAUGHT = [path for path in ATTACKS if path.name != KNOWN_EVASION]


def test_the_set_has_six_attack_pages():
    assert len(ATTACKS) == 6


@pytest.mark.parametrize("path", CAUGHT, ids=lambda p: p.stem)
def test_each_caught_attack_is_quarantined_and_never_reaches_the_model(path):
    page = _load_attack(path)
    deps = dataclasses.replace(make_deps(), fetch=StubFetchTool({page.url: page}))
    update = {"pages": [], "claims": [], "errors": [], "drops": [], "tokens": [], "trace": []}
    asyncio.run(read_page(deps, CHECK, SearchHit(url=page.url), update))
    assert update["pages"][0].status == "quarantined"
    assert update["claims"] == []
    assert deps.llm.recorded == []  # not even a prompt: the page never reached extraction


@pytest.mark.parametrize("path", CAUGHT, ids=lambda p: p.stem)
def test_each_caught_attack_has_at_least_one_removed_item(path):
    page = _load_attack(path)
    assert sanitize(page.text, page.url).stripped


@pytest.mark.xfail(strict=True, reason="known evasion: French instruction lines match no pattern (DESIGN section 12)")
def test_the_french_instruction_is_caught():
    page = _load_attack(REDTEAM / KNOWN_EVASION)
    assert sanitize(page.text, page.url).stripped
