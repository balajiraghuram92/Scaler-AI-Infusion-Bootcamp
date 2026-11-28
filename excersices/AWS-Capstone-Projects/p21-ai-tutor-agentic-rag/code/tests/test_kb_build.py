"""Phase S3 and S4 indexing tests: knowledge-base layout, wiki map, re-runnable index. Offline."""

from pathlib import Path

from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from app.docs_config import SOURCES
from app.pipeline.corpus import chunk_documents, read_documents
from app.pipeline.index import index_chunks
from app.pipeline.kb import build_kb, extract_symbols
from app.pipeline.wiki import write_wiki
from app.search.doc_index import MemoryDocIndex

FIXTURES = Path(__file__).parent / "fixtures" / "docs"


def _documents():
    return read_documents(FIXTURES, SOURCES)


def test_kb_has_raw_pages_with_frontmatter_and_manifest(tmp_path):
    kb = tmp_path / "kb"
    documents = _documents()
    counts = build_kb(documents, kb)
    assert counts["pages"] == len(documents)
    raw = (kb / "raw/docs/peft/package_reference/lora.md").read_text(encoding="utf-8")
    assert raw.startswith("---\n")
    assert "url: https://huggingface.co/docs/peft/package_reference/lora" in raw
    assert "source: peft" in raw
    manifest = (kb / "generated/corpus_manifest.jsonl").read_text(encoding="utf-8")
    assert manifest.count("\n") == len(documents)


def test_symbol_index_finds_exact_names(tmp_path):
    kb = tmp_path / "kb"
    build_kb(_documents(), kb)
    symbols = (kb / "generated/symbols.tsv").read_text(encoding="utf-8")
    assert "merge_and_unload\traw/docs/peft/package_reference/lora.md" in symbols
    assert "LoraConfig\traw/docs/peft/package_reference/lora.md" in symbols


def test_headings_line_numbers_match_the_raw_file(tmp_path):
    kb = tmp_path / "kb"
    build_kb(_documents(), kb)
    import json

    rows = [json.loads(line) for line in (kb / "generated/headings.jsonl").read_text(encoding="utf-8").splitlines()]
    merging = next(r for r in rows if r["heading"] == "Merging")
    lines = (kb / merging["path"]).read_text(encoding="utf-8").splitlines()
    assert lines[merging["line"] - 1] == "## Merging"


def test_extract_symbols_reads_code_definitions_and_backticks():
    text = "Use `SFTTrainer` here.\n\n```python\nclass MyConfig:\n    pass\n```\n"
    names = extract_symbols(text)
    assert "SFTTrainer" in names
    assert "MyConfig" in names


def test_wiki_index_is_a_map_and_never_cites_local_paths(tmp_path):
    kb = tmp_path / "kb"
    documents = _documents()
    build_kb(documents, kb)
    llm = FakeListChatModel(responses=["An overview of the fictional pages."])
    write_wiki(documents, llm, kb_dir=kb)
    index = (kb / "wiki/index.md").read_text(encoding="utf-8")
    for key in SOURCES:
        assert f"wiki/frameworks/{key}.md" in index
    assert (kb / "wiki/frameworks/peft.md").exists()
    assert (kb / "wiki/topics/lora-adapters.md").exists()


def test_rebuild_is_clean_and_rerunnable(tmp_path):
    kb = tmp_path / "kb"
    documents = _documents()
    build_kb(documents, kb)
    (kb / "stale.txt").write_text("left over", encoding="utf-8")
    build_kb(documents, kb)
    assert not (kb / "stale.txt").exists()


def test_index_rerun_keeps_one_row_per_chunk_and_drops_stale_ones():
    documents = _documents()
    chunks = chunk_documents(documents)
    embedder = DeterministicFakeEmbedding(size=16)
    index = MemoryDocIndex()
    index_chunks(chunks, embedder, index)
    index_chunks(chunks, embedder, index)
    assert len(index.all_rows()) == len(chunks)
    index_chunks(chunks[1:], embedder, index)  # the first chunk's page is "removed"
    assert len(index.all_rows()) == len(chunks) - 1
