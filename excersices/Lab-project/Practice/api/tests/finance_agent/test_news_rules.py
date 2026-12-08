"""Lab 2E news rules, checked in code before any model call: one allowed source, a two-day window, a cited id."""

import datetime

from bots.finance_agent.finance.fixtures_io import load_news
from bots.finance_agent.finance.news_rules import check_news_draft
from tests.finance_agent.helpers import FIXTURES

AS_OF = datetime.date(2026, 11, 20)  # window is 18 Nov to 20 Nov 2026
ITEMS = load_news(FIXTURES)


def test_bullets_citing_in_window_items_pass():
    assert check_news_draft(["Lease signed [N1].", "Fuel costs rose [N2]."], ITEMS, AS_OF) == []


def test_a_stale_item_is_outside_the_window():
    problems = check_news_draft(["Old timetable news [N4]."], ITEMS, AS_OF)
    assert problems == ["N4 is dated 2026-11-10, outside 2026-11-18 to 2026-11-20"]


def test_a_bullet_without_a_source_id_fails():
    problems = check_news_draft(["Fuel costs rose sharply."], ITEMS, AS_OF)
    assert problems and problems[0].startswith("no source id in bullet")


def test_an_unknown_id_fails():
    assert check_news_draft(["Made-up story [N9]."], ITEMS, AS_OF) == ["unknown source N9"]


def test_a_source_outside_the_allow_list_fails():
    problems = check_news_draft(["Lease signed [N1]."], ITEMS, AS_OF, allowed_sources=frozenset({"Reuters"}))
    assert problems == ["N1 comes from Harbor Wire (fictional), which is not an allowed source"]


def test_every_fixture_item_has_an_https_link():
    assert all(item.url.startswith("https://") for item in ITEMS)
