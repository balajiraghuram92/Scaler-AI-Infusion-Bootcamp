"""Phase S2 tests: cleaning, fence-aware chunking, URLs. Offline, FICTIONAL fixtures only."""

from pathlib import Path

from app.docs_config import SOURCES
from app.pipeline.chunking import chunk_page, split_sections
from app.pipeline.clean import clean_markdown, page_url
from app.pipeline.corpus import read_documents

FIXTURES = Path(__file__).parent / "fixtures" / "docs"


def _doc(**overrides):
    base = {"doc_id": "peft/x", "source": "peft", "label": "PEFT (LoRA & adapters)",
            "title": "X", "url": "https://huggingface.co/docs/peft/x"}
    base.update(overrides)
    return base


def test_clean_removes_licence_comment_and_doc_tags_but_keeps_code():
    text = (
        "<!-- licence -->\n# Title\n\n<Tip>\nkeep this\n[[autodoc]] peft.LoraConfig\n\n"
        "```html\n<div>kept inside code</div>\n```\n"
    )
    cleaned = clean_markdown(text)
    assert "licence" not in cleaned
    assert "<Tip>" not in cleaned
    assert "[[autodoc]]" not in cleaned
    assert "keep this" in cleaned
    assert "<div>kept inside code</div>" in cleaned


def test_hash_comment_inside_code_is_not_a_heading():
    markdown = "# Title\n\nIntro.\n\n## Usage\n\n```python\n# a comment, not a title\n## not a heading\n```\n"
    sections = split_sections(markdown)
    assert [s.heading for s in sections] == ["", "Usage"]
    assert "# a comment, not a title" in sections[1].text


def test_no_chunk_splits_a_code_block():
    long_code = "```python\n" + "x = 1\n" * 900 + "```"
    markdown = "## Big example\n\nBefore the code.\n\n" + long_code + "\n\nAfter the code.\n"
    rows = chunk_page(_doc(), markdown)
    for row in rows:
        assert row["text"].count("```") % 2 == 0, "a chunk holds half a fence"
    assert any(long_code in row["text"] for row in rows), "the whole code block must stay in one chunk"


def test_every_chunk_has_a_public_url_and_a_heading_path():
    documents = read_documents(FIXTURES, SOURCES)
    assert documents, "fixture pages must be read"
    for doc in documents:
        assert doc["url"].startswith(SOURCES[doc["source"]]["url_base"])
        for row in chunk_page(doc, doc["text"]):
            assert row["url"] == doc["url"]
            assert "wiki/" not in row["url"] and "raw/" not in row["url"]
            assert row["search_text"].startswith(SOURCES[doc["source"]]["label"])


def test_search_text_prepends_source_title_and_heading():
    rows = chunk_page(_doc(title="LoRA", label="PEFT (LoRA & adapters)"),
                      "## Usage\n\nSet the rank r in LoraConfig. " * 3)
    assert rows[0]["search_text"].startswith("PEFT (LoRA & adapters) > LoRA > Usage")


def test_page_urls_follow_each_site_convention():
    assert page_url("peft", "package_reference/lora.md", SOURCES["peft"]["url_base"]) == \
        "https://huggingface.co/docs/peft/package_reference/lora"
    assert page_url("openai_agents", "handoffs.md", SOURCES["openai_agents"]["url_base"]) == \
        "https://openai.github.io/openai-agents-python/handoffs/"
    assert page_url("trl", "index.md", SOURCES["trl"]["url_base"]) == "https://huggingface.co/docs/trl/"


def test_excluded_translations_are_skipped(tmp_path):
    root = tmp_path / "openai_agents"
    (root / "ja").mkdir(parents=True)
    (root / "ja" / "guide.md").write_text("# Japanese\n\ntext\n", encoding="utf-8")
    (root / "guide.md").write_text("# Guide\n\ntext\n", encoding="utf-8")
    documents = read_documents(tmp_path, {"openai_agents": SOURCES["openai_agents"]})
    assert [d["relative"] for d in documents] == ["guide.md"]
