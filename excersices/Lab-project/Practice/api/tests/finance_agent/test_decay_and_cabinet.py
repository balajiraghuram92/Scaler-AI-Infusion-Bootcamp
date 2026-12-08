"""Forgetting curve (site 2.8) and the episodic cabinet (site 2.4). Offline: a keyword embedding stands in for the live one."""

import math

import pytest
from langchain_core.embeddings import Embeddings

from bots.finance_agent.memory.cabinet import EpisodicCabinet
from bots.finance_agent.memory.decay import retention, stability

VOCAB = ["login", "fee", "rebalance", "bond", "stock"]


class KeywordEmbeddings(Embeddings):
    """Counts vocabulary words. Here 'close in meaning' means sharing words, which is enough for offline tests."""

    def _vector(self, text: str) -> list[float]:
        lowered = text.lower()
        return [float(lowered.count(word)) for word in VOCAB]

    def embed_documents(self, texts):
        return [self._vector(text) for text in texts]

    def embed_query(self, text):
        return self._vector(text)


@pytest.fixture
def cabinet() -> EpisodicCabinet:
    return EpisodicCabinet(KeywordEmbeddings())


def test_a_new_note_is_fully_retained():
    assert retention(0) == 1.0


def test_retention_is_one_over_e_at_the_stability_point():
    assert retention(7.0) == pytest.approx(math.exp(-1))


def test_each_recall_doubles_the_stability():
    assert stability(0) == 7.0 and stability(1) == 14.0 and stability(3) == 56.0
    assert retention(14.0, recalls=1) == pytest.approx(math.exp(-1))


def test_older_notes_are_weaker():
    values = [retention(day) for day in range(0, 30, 3)]
    assert values == sorted(values, reverse=True)


def test_negative_inputs_fail_fast():
    with pytest.raises(ValueError):
        retention(-1)
    with pytest.raises(ValueError):
        stability(-1)
    with pytest.raises(ValueError):
        stability(0, base_days=0)


def test_query_finds_the_note_that_shares_the_words(cabinet):
    cabinet.put("user-a", "n1", "login fails after the update", day=1)
    cabinet.put("user-a", "n2", "the fee was never explained", day=1)
    best = cabinet.query("user-a", "a login problem", today=1, k=1)
    assert [recall.note_id for recall in best] == ["n1"]


def test_users_never_see_each_others_notes(cabinet):
    cabinet.put("user-a", "n1", "login fails", day=1)
    assert cabinet.query("user-b", "login", today=1) == []


def test_the_user_id_is_required(cabinet):
    with pytest.raises(ValueError, match="user_id"):
        cabinet.put("", "n1", "login", day=1)
    with pytest.raises(ValueError, match="user_id"):
        cabinet.query("", "login", today=1)


def test_recall_strengthens_the_note_and_age_weakens_it(cabinet):
    cabinet.put("user-a", "a", "login fails", day=0)
    cabinet.put("user-a", "b", "login fails again with rebalance", day=0)  # similarity about 0.71 to 'login'
    first = cabinet.query("user-a", "login", today=0, k=1)
    assert first[0].note_id == "a"  # 'a' is returned once, so it gets one recall
    later = {recall.note_id: recall for recall in cabinet.query("user-a", "login", today=14, k=2)}
    assert later["a"].retention == pytest.approx(math.exp(-1), abs=1e-4)  # 14 days, stability 14 after one recall
    assert later["b"].retention == pytest.approx(math.exp(-2), abs=1e-4)  # 14 days, stability 7, never recalled


def test_the_cap_forgets_the_oldest_note_first():
    cabinet = EpisodicCabinet(KeywordEmbeddings(), max_notes=2)
    cabinet.put("user-a", "old", "login", day=1)
    cabinet.put("user-a", "mid", "login", day=2)
    cabinet.put("user-a", "new", "login", day=3)
    ids = {recall.note_id for recall in cabinet.query("user-a", "login", today=3, k=5)}
    assert ids == {"mid", "new"}


def test_a_duplicate_note_id_is_refused(cabinet):
    cabinet.put("user-a", "n1", "login", day=1)
    with pytest.raises(ValueError, match="already exists"):
        cabinet.put("user-a", "n1", "fee", day=2)


def test_empty_text_and_a_bad_k_fail_fast(cabinet):
    with pytest.raises(ValueError, match="empty"):
        cabinet.put("user-a", "n1", "   ", day=1)
    cabinet.put("user-a", "n1", "login", day=1)
    with pytest.raises(ValueError, match="k must"):
        cabinet.query("user-a", "login", today=1, k=0)


def test_a_question_with_no_vocabulary_word_scores_zero(cabinet):
    cabinet.put("user-a", "n1", "login", day=1)
    result = cabinet.query("user-a", "zzz", today=1)
    assert result[0].similarity == 0.0
