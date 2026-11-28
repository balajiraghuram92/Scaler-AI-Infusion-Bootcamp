"""Planned unit tests from DESIGN section 12, item 9: chunker token budget, RRF, source filter before
ranking, pinned config values, and the API source check. Offline: no network, no .env, fake embeddings.
The owner-filter isolation test (user A cannot read user B's notes) is in test_acceptance.py."""

from langchain_core.embeddings import DeterministicFakeEmbedding  # noqa: F401  (keeps the fixture set importable)

from app.docs_config import (
    BM25_TOP_K,
    CHUNK_TOKENS,
    CONTEXT_TOKEN_BUDGET,
    DENSE_TOP_K,
    FINAL_TOP_K,
    KB_COMMAND_LIMIT,
    KB_COMMAND_TIMEOUT,
    KB_MAX_OUTPUT_CHARS,
    RRF_K,
    SOURCES,
)
from app.pipeline.chunking import pack_sections, split_sections
from app.pipeline.packing import count_tokens
from app.search.doc_index import IndexRow, MemoryDocIndex
from app.search.fusion import rrf
from app.site_api import check_sources


def test_count_tokens_is_length_over_four_plus_one():
    assert count_tokens("") == 1
    assert count_tokens("abcd") == 2
    assert count_tokens("x" * 400) == 101


def test_packed_chunks_stay_within_the_token_target_when_every_unit_fits():
    markdown = "# A\n" + "\n\n".join(f"Paragraph {i} " + "word " * 20 for i in range(12))
    pairs = pack_sections(split_sections(markdown), target=60)
    assert len(pairs) > 1
    assert all(count_tokens(text) <= 60 for _, text in pairs)


def test_a_long_prose_section_is_cut_at_lines_and_no_word_is_lost():
    body = "\n".join(" ".join(f"w{line}_{word}" for word in range(20)) for line in range(15))
    pairs = pack_sections(split_sections("# Long\n" + body), target=40)
    assert len(pairs) > 1
    heading_words = len("# Long".split())  # the heading line stays in its first piece
    assert sum(len(text.split()) for _, text in pairs) == 15 * 20 + heading_words


def test_rrf_scores_a_chunk_found_by_both_lists_above_one_found_by_one():
    scores = rrf([["a", "b"], ["b", "c"]])
    assert scores["b"] > scores["a"] > 0 and scores["b"] > scores["c"]
    assert scores["a"] == 1 / (RRF_K + 1)


def test_rrf_uses_positions_only_and_takes_k_as_a_parameter():
    assert rrf([["a"]], k=0)["a"] == 1.0
    assert rrf([[], []]) == {}


def test_dense_search_filters_by_source_before_taking_the_top_n():
    index = MemoryDocIndex()
    trl = [IndexRow(f"t{i}", "trl", "T", "u", "h", "x", "x", [1.0, 0.0]) for i in range(5)]
    peft = [IndexRow(f"p{i}", "peft", "P", "u", "h", "y", "y", [0.0, 1.0]) for i in range(2)]
    index.upsert(trl + peft)
    hits = index.dense([1.0, 0.0], {"peft"}, limit=2)  # the trl rows are all closer to the query
    assert {row.chunk_id for row in hits} == {"p0", "p1"}


def test_three_sources_with_site_style_urls():
    assert set(SOURCES) == {"peft", "trl", "openai_agents"}
    for source in SOURCES.values():
        assert source["url_base"].startswith("https://") and source["url_base"].endswith("/")


def test_pinned_retrieval_and_shell_limits():
    assert (CHUNK_TOKENS, DENSE_TOP_K, BM25_TOP_K, RRF_K, FINAL_TOP_K) == (600, 15, 15, 60, 6)
    assert (CONTEXT_TOKEN_BUDGET, KB_COMMAND_LIMIT, KB_COMMAND_TIMEOUT, KB_MAX_OUTPUT_CHARS) == (4000, 8, 8, 12_000)


def test_none_source_list_means_all_sources():
    assert check_sources(None, SOURCES) == list(SOURCES)


def test_source_list_drops_duplicates_and_keeps_the_learners_order():
    assert check_sources(["trl", "peft", "trl"], SOURCES) == ["trl", "peft"]
