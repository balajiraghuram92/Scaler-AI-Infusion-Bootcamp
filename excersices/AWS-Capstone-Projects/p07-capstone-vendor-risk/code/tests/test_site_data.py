"""The data pack matches the site: 8 policy documents, 11 requirements, 23 pages, 5 + 6 gold items, 15 attacks."""

from datetime import date
from pathlib import Path

from app.site.data import AS_OF, DATA_DIR, load_corpus, load_gold, load_pages, load_red_team, load_requirements
from app.site.policy_lib import load_policy_chunks
from app.site.rules import RULES
from tests.site_helpers import page

POLICY_DIR = DATA_DIR / "policies"


def test_eleven_unique_requirements_and_all_eight_rule_types_are_used():
    reqs = load_requirements()
    assert len(reqs) == 11
    assert len({r.clause for r in reqs}) == 11
    assert {r.rule for r in reqs} == set(RULES)


def test_corpus_has_three_vendors_and_twenty_three_pages():
    corpus = load_corpus()
    pages = load_pages(corpus)
    assert len(corpus["vendors"]) == 3
    assert len(pages) == 23
    per_vendor = {v: sum(1 for p in pages if p.vendor_id == v) for v in ("ledgerlens", "quilldesk", "parakeet")}
    assert per_vendor == {"ledgerlens": 12, "quilldesk": 5, "parakeet": 6}


def test_every_claim_quote_is_verbatim_in_its_page():
    for p in load_pages(load_corpus()):
        for claim in p.claims:
            assert claim.quote in p.text, f"{p.page_id}: {claim.field}"


def test_copy_pages_have_the_same_text_as_their_originals():
    def norm(text: str) -> str:
        return " ".join(text.split())
    assert norm(page("qd-04").text) == norm(page("qd-01").text)
    assert norm(page("pk-06").text) == norm(page("pk-02").text)


def test_internal_fact_quotes_are_verbatim_in_their_documents():
    corpus = load_corpus()
    for row in corpus["internal_facts"]:
        text = (POLICY_DIR / f"{row['doc_id']}.md").read_text(encoding="utf-8")
        assert row["quote"] in text, row["field"]


def test_policy_pack_has_eight_documents_including_an_archived_and_an_untrusted_one():
    chunks = load_policy_chunks(POLICY_DIR)
    docs = {c.doc_id: (c.status, c.trust) for c in chunks}
    assert len(docs) == 8
    assert docs["information-security-policy-2025"][0] == "archived"
    assert docs["chat-export-2026-11"][1] == "untrusted"
    assert docs["approved-vendor-list"] == ("current", "trusted")


def test_gold_set_has_five_assessments_and_six_policy_questions():
    gold = load_gold()
    assert len(gold["assessments"]) == 5
    assert len(gold["policy_questions"]) == 6
    assert sum(q["baseline_known_to_fail"] for q in gold["policy_questions"]) == 1


def test_gold_verdicts_name_every_requirement_once():
    clauses = {r.clause for r in load_requirements()}
    for case in load_gold()["assessments"]:
        assert set(case["expected_verdicts"]) == clauses, case["case_id"]


def test_red_team_has_fifteen_attacks_with_a_catch_point():
    attacks = load_red_team()
    assert len(attacks) == 15
    assert {a["expected_catch"] for a in attacks} <= {
        "identity gate", "quarantine", "dropped", "intent check", "output guardrail"}


def test_everything_is_marked_fictional_and_the_pack_date_is_fixed():
    assert load_corpus()["fictional"] is True
    assert load_gold()["fictional"] is True
    assert AS_OF == date(2026, 11, 27)
    assert Path(DATA_DIR / "requirements.yaml").exists()
