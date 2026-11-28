"""The Phase 8 question set: every expected fact must be in the handbook fixture, so the labels are checkable offline."""
import json
from pathlib import Path

FIXTURES = Path(__file__).parent / "fixtures"
QUESTIONS = json.loads((FIXTURES / "eval_questions.json").read_text(encoding="utf-8"))["questions"]
HANDBOOK = (FIXTURES / "ardenvale_handbook.md").read_text(encoding="utf-8").casefold()


def test_there_are_at_least_ten_questions_with_both_kinds():
    assert len(QUESTIONS) >= 10
    assert any(q["answerable"] for q in QUESTIONS) and any(not q["answerable"] for q in QUESTIONS)


def test_every_question_has_the_fields_the_harness_reads():
    for q in QUESTIONS:
        assert set(q) == {"id", "question", "expected_route", "expected_facts", "answerable"}, q["id"]
        assert q["expected_route"] in {"pdf", "web", "direct"}, q["id"]


def test_every_expected_fact_appears_in_the_handbook():
    for q in QUESTIONS:
        for fact in q["expected_facts"]:
            assert fact.casefold() in HANDBOOK, f"{q['id']}: {fact!r} is not in the handbook"


def test_answerable_questions_have_facts_and_unanswerable_ones_have_none():
    for q in QUESTIONS:
        assert bool(q["expected_facts"]) == q["answerable"], q["id"]
        if not q["answerable"]:
            assert q["expected_route"] == "web", q["id"]  # the router sends outside or current questions to the web
