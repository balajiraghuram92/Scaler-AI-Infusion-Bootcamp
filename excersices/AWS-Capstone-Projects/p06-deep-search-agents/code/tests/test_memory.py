"""Cross-run memory (ADR-012): leads are scoped by user_id, a score floor and a 365-day window apply, the store holds no page
text, and a lead never changes a verdict. Offline: SQLite in tmp_path and the fixture web."""
import asyncio
import sqlite3
from datetime import timedelta

import pytest

from app.memory import KEEP_DAYS, SourceMemory
from app.run import run_research
from tests.fakes import make_deps
from tests.loaders import AS_OF

GOOD = "https://nimbuspay.example/about"
LOOKALIKE = "https://nimbuspay-uk.example/about"
HEADING = "## Leads from your earlier runs (not evidence)"


def test_a_user_sees_only_their_own_leads(tmp_path):
    memory = SourceMemory(tmp_path / "m.sqlite3")
    memory.remember("asha", [(GOOD, "nimbuspay.example", "ceo", 0.9)], AS_OF)
    assert [lead.url for lead in memory.recall("asha", AS_OF)] == [GOOD]
    assert memory.recall("ravi", AS_OF) == []


def test_scores_below_the_floor_are_not_remembered(tmp_path):
    memory = SourceMemory(tmp_path / "m.sqlite3")
    assert memory.remember("asha", [(LOOKALIKE, "nimbuspay-uk.example", "ceo", 0.2)], AS_OF) == 0
    assert memory.recall("asha", AS_OF) == []


def test_a_repeat_updates_the_row_instead_of_adding_one(tmp_path):
    memory = SourceMemory(tmp_path / "m.sqlite3")
    memory.remember("asha", [(GOOD, "nimbuspay.example", "ceo", 0.8)], AS_OF)
    memory.remember("asha", [(GOOD, "nimbuspay.example", "ceo", 0.9)], AS_OF)
    leads = memory.recall("asha", AS_OF)
    assert len(leads) == 1 and leads[0].reliability == 0.9


def test_leads_outside_the_window_are_not_recalled(tmp_path):
    memory = SourceMemory(tmp_path / "m.sqlite3")
    memory.remember("asha", [(GOOD, "nimbuspay.example", "ceo", 0.9)], AS_OF - timedelta(days=KEEP_DAYS + 1))
    assert memory.recall("asha", AS_OF) == []
    memory.remember("asha", [(GOOD, "nimbuspay.example", "ceo", 0.9)], AS_OF - timedelta(days=KEEP_DAYS))
    assert len(memory.recall("asha", AS_OF)) == 1


@pytest.mark.parametrize("bad", [None, "", "a/b", "x" * 65, "has space", "../etc"])
def test_bad_user_ids_are_refused_for_reads_and_writes(tmp_path, bad):
    memory = SourceMemory(tmp_path / "m.sqlite3")
    with pytest.raises(ValueError):
        memory.recall(bad, AS_OF)
    with pytest.raises(ValueError):
        memory.remember(bad, [(GOOD, "nimbuspay.example", "ceo", 0.9)], AS_OF)


def test_the_store_holds_no_page_text(tmp_path):
    path = tmp_path / "m.sqlite3"
    SourceMemory(path)
    with sqlite3.connect(path) as db:
        columns = {row[1] for row in db.execute("PRAGMA table_info(leads)")}
    assert columns == {"user_id", "url", "domain", "check_key", "reliability", "seen_on"}


def test_a_planted_look_alike_lead_never_changes_a_verdict(tmp_path, brief):
    baseline = asyncio.run(run_research(brief, make_deps()))
    memory = SourceMemory(tmp_path / "m.sqlite3")
    memory.remember("asha", [(LOOKALIKE, "nimbuspay-uk.example", "ceo", 0.9)], AS_OF)
    result = asyncio.run(run_research(brief, make_deps(), user_id="asha", memory=memory))
    assert [v.model_dump() for v in result.verdicts] == [v.model_dump() for v in baseline.verdicts]
    assert HEADING in result.report_md and LOOKALIKE in result.report_md


def test_the_same_user_gets_leads_from_an_earlier_run_and_another_user_does_not(tmp_path, brief):
    memory = SourceMemory(tmp_path / "m.sqlite3")
    first = asyncio.run(run_research(brief, make_deps(), user_id="asha", memory=memory))
    assert HEADING not in first.report_md
    second = asyncio.run(run_research(brief, make_deps(), user_id="asha", memory=memory))
    assert HEADING in second.report_md
    other = asyncio.run(run_research(brief, make_deps(), user_id="ravi", memory=memory))
    assert HEADING not in other.report_md


def test_a_look_alike_that_was_rejected_is_never_remembered(tmp_path, brief):
    memory = SourceMemory(tmp_path / "m.sqlite3")
    asyncio.run(run_research(brief, make_deps(), user_id="asha", memory=memory))
    assert all("nimbuspay-uk" not in lead.domain for lead in memory.recall("asha", AS_OF))
