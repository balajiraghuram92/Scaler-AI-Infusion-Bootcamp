"""Word forms: a plural, -ing or -ed ending matches its base word. Short words and 'ss' endings stay whole."""

import pytest

from app.core.text import content_terms, coverage
from app.retrieval.memory_store import MemoryChunkStore
from app.retrieval.store import Passage


def test_refunded_matches_refund():
    assert content_terms("refunded") == content_terms("refund") == {"refund"}


def test_refund_question_is_covered_by_a_passage_that_says_refunded():
    text = "Unused fees are refunded within that window."

    assert coverage(content_terms("refund window"), text) == 1.0


def test_store_returns_the_refunded_passage_for_a_refund_question():
    store = MemoryChunkStore()
    store.add([
        Passage(passage_id="p2-c2", source="handbook.md", text="Unused fees are refunded in full.", page=2)
    ])

    assert [p.passage_id for p in store.search("refund", k=3)] == ["p2-c2"]


@pytest.mark.parametrize(
    "plural_or_verb, base",
    [("reports", "report"), ("reported", "report"), ("meetings", "meeting"), ("rides", "ride")],
)
def test_plural_and_verb_forms_match_the_base_word(plural_or_verb, base):
    assert content_terms(plural_or_verb) == content_terms(base)


@pytest.mark.parametrize("word", ["need", "bus", "bed", "class", "thing"])
def test_short_words_and_ss_endings_stay_whole(word):
    assert content_terms(word) == {word}


def test_stop_words_are_still_removed():
    assert content_terms("what is the refund?") == {"refund"}


@pytest.mark.parametrize(
    "plural, base",
    [("passes", "pass"), ("matches", "match"), ("boxes", "box"), ("classes", "class")],
)
def test_es_plurals_after_a_sibilant_match_the_base(plural, base):
    assert content_terms(plural) == content_terms(base)


def test_es_is_not_stripped_after_other_letters():
    # 'bases' is the plural of 'base', so only the 's' goes: 'es' is stripped only after s, x, ch or sh.
    assert content_terms("bases") == content_terms("base") == {"base"}


def test_a_pass_question_is_covered_by_a_passage_that_says_passes():
    assert coverage(content_terms("pass"), "The rider passes the safety test.") == 1.0
