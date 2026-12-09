"""Batch chunking and queue lifecycle, then the three-pass pipeline with fakes: done-guard, human routing, staleness."""

import pytest

from bots.localizer.batching import BatchStatus, SimulatedBatchQueue, chunk_by_words
from bots.localizer.models import BatchItem, Glossary, ItemState, SourceString
from bots.localizer.pipeline import approve, group_by_score, is_done, return_item, run_pipeline, stale_keys
from bots.localizer.scoring import FakeBatchScorer, FakeDraftScanner
from bots.localizer.translator_client import FakeTranslator


def _item(key: str, words: int) -> BatchItem:
    return BatchItem(key=key, locale="ja-JP", source=" ".join(["w"] * words), target="x")


def test_chunks_respect_max_and_rebalance_a_short_tail() -> None:
    items = [_item(f"k{i}", 3) for i in range(10)]  # 30 words in total
    chunks = chunk_by_words(items, min_words=5, max_words=10)

    sums = [sum(len(i.source.split()) for i in chunk) for chunk in chunks]
    assert sums == [9, 9, 6, 6]  # greedy would leave a 3-word tail; it is rebalanced
    assert [i.key for chunk in chunks for i in chunk] == [i.key for i in items]  # order kept, nothing lost


def test_word_count_is_whitespace_for_latin_and_half_characters_rounded_up_for_cjk() -> None:
    from bots.localizer.batching import word_count

    assert word_count("Start the race", "en-US") == 3
    assert word_count("開始します", "ja-JP") == 3  # 5 characters -> ceil(5 / 2)
    assert word_count("开始比赛", "zh-CN") == 2  # 4 characters -> 2
    assert word_count("", "ja-JP") == 0
    assert word_count("   ", "en-US") == 0


def test_chunk_budget_uses_source_locale_for_cjk_sources() -> None:
    # six CJK characters per item = 3 words each; max 6 words -> two items per chunk
    items = [
        BatchItem(key=f"k{i}", locale="en-US", source="開始比賽中止", target="x", source_locale="ja-JP")
        for i in range(4)
    ]
    chunks = chunk_by_words(items, min_words=0, max_words=6)
    assert [len(c) for c in chunks] == [2, 2]


def test_chunking_rejects_bad_bounds() -> None:
    with pytest.raises(ValueError):
        chunk_by_words([], min_words=10, max_words=5)


def test_batch_queue_lifecycle_and_collect_guard() -> None:
    queue = SimulatedBatchQueue(FakeBatchScorer(overrides={"a": 2}), polls_to_complete=3)
    job = queue.submit([_item("a", 2), _item("b", 2)])

    with pytest.raises(RuntimeError):
        queue.collect(job)  # not completed yet
    assert [queue.poll(job) for _ in range(3)] == [BatchStatus.VALIDATING, BatchStatus.IN_PROGRESS, BatchStatus.COMPLETED]
    scores = queue.collect(job)
    assert scores["a"] == 2
    assert set(scores) == {"a", "b"}
    with pytest.raises(ValueError):
        queue.submit([])


def test_pipeline_end_to_end_on_catalog_and_done_guard(catalog: list[SourceString], glossary: Glossary) -> None:
    queue = SimulatedBatchQueue(FakeBatchScorer(overrides={"menu.start": 4}), polls_to_complete=3)
    items = run_pipeline(catalog, "ja-JP", FakeTranslator(), FakeDraftScanner(default_score=4), queue, glossary)

    assert len(items) == 40
    human = [i for i in items if i.state is ItemState.NEEDS_HUMAN]
    assert [i.source.key for i in human] == ["track.gender_complex"]
    done = [i for i in items if is_done(i)]
    assert len(done) == 39
    assert all(i.state is ItemState.SCORED for i in done)
    assert all(1 <= i.passes[-1].score <= 5 for i in done)

    # the done-guard: a human-routed item can never be approved or returned
    with pytest.raises(ValueError):
        approve(human[0])
    with pytest.raises(ValueError):
        return_item(human[0], "no score yet")

    menu_start = next(i for i in done if i.source.key == "menu.start")
    assert menu_start.passes[-1].score == 4  # override reached pass 3
    approve(menu_start)
    assert menu_start.state is ItemState.APPROVED

    other = next(i for i in done if i.source.key == "menu.quit")
    with pytest.raises(ValueError):
        return_item(other, "   ")  # a return needs a reason
    return_item(other, "Wrong register for a game menu")
    assert other.state is ItemState.RETURNED and other.return_reason

    grouped = group_by_score(done)
    assert list(grouped) == sorted(grouped)  # lowest score band first
    assert sum(len(v) for v in grouped.values()) == 39


def test_mask_parity_failure_routes_to_human(make_source, glossary: Glossary) -> None:
    class DroppingTranslator(FakeTranslator):
        """Returns text without any span wrappers, so every masked id goes missing."""

        def translate_html(self, masked_html: str, locale: str) -> str:
            return "Velocidad"

    source = make_source("Speed: {speed} km/h", key="hud.speed")
    queue = SimulatedBatchQueue(FakeBatchScorer(), polls_to_complete=2)
    (item,) = run_pipeline([source], "es-ES", DroppingTranslator(), FakeDraftScanner(), queue, glossary)

    assert item.state is ItemState.NEEDS_HUMAN
    assert item.issues[0].code == "M001"


def test_changed_source_marks_draft_stale_without_overwriting(make_source, glossary: Glossary) -> None:
    original = make_source("Start", key="menu.start")
    queue = SimulatedBatchQueue(FakeBatchScorer(), polls_to_complete=2)
    items = run_pipeline([original], "ja-JP", FakeTranslator(), FakeDraftScanner(), queue, glossary)

    changed = make_source("Start the race", key="menu.start")
    assert stale_keys(items, [changed]) == ["menu.start"]
    assert items[0].draft is not None and items[0].draft.text == "[ja] Start"  # draft untouched
