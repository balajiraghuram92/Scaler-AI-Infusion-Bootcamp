"""Step 3b: wiki/ pages for navigation: a start page, one LLM overview per source, topic pages.

The wiki is a map for the agent to read first (`cat wiki/index.md`). It is never cited:
answers cite the public URL of a raw/ page. The LLM is injected, so tests pass a fake.
"""

from pathlib import Path

from app.docs_config import KB_DIR, SOURCES, TOPICS

TOPIC_LIMIT = 25


def message_text(message) -> str:
    """Plain text from a chat model reply, whether its content is a string or blocks."""
    content = message.content
    if isinstance(content, str):
        return content.strip()
    return "".join(block.get("text", "") for block in content if isinstance(block, dict)).strip()


def source_prompt(label: str, documents: list[dict]) -> str:
    titles = "\n".join(f"- {doc['title']}" for doc in documents[:60])
    return (
        f"In 6 to 8 sentences, describe what the {label} documentation covers, for a learner. "
        "Use only these page titles as evidence. Do not add links, citations or code.\n"
        f"Page titles:\n{titles}"
    )


def _topic_pages(documents: list[dict], keywords: list[str]) -> list[dict]:
    scored = []
    for doc in documents:
        haystack = (doc["title"] + " " + doc["text"]).lower()
        hits = sum(haystack.count(keyword) for keyword in keywords)
        if hits:
            scored.append((hits, doc))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [doc for _, doc in scored[:TOPIC_LIMIT]]


def write_wiki(documents: list[dict], llm, kb_dir: Path = KB_DIR, sources: dict = SOURCES) -> int:
    """Write wiki/index.md, wiki/frameworks/<source>.md and wiki/topics/<topic>.md."""
    wiki = kb_dir / "wiki"
    (wiki / "frameworks").mkdir(parents=True, exist_ok=True)
    (wiki / "topics").mkdir(parents=True, exist_ok=True)
    for key, cfg in sources.items():
        docs = [doc for doc in documents if doc["source"] == key]
        overview = message_text(llm.invoke(source_prompt(cfg["label"], docs)))
        pages = "\n".join(f"- `raw/docs/{doc['doc_id']}.md`: {doc['title']}" for doc in docs)
        (wiki / "frameworks" / f"{key}.md").write_text(
            f"# {cfg['label']}\n\n{overview}\n\n## All {len(docs)} pages\n\n{pages}\n",
            encoding="utf-8",
        )
    topic_lines = []
    for topic, keywords in TOPICS.items():
        pages = _topic_pages(documents, keywords)
        listing = "\n".join(f"- `raw/docs/{doc['doc_id']}.md` ({doc['source']}): {doc['title']}" for doc in pages)
        (wiki / "topics" / f"{topic}.md").write_text(
            f"# Topic: {topic.replace('-', ' ')}\n\nPages that discuss this topic:\n\n{listing}\n",
            encoding="utf-8",
        )
        topic_lines.append(f"- {topic.replace('-', ' ')} -> `wiki/topics/{topic}.md` ({len(pages)} pages)")
    source_lines = "\n".join(
        f"- **{cfg['label']}** (`{key}`) -> `wiki/frameworks/{key}.md`" for key, cfg in sources.items()
    )
    (wiki / "index.md").write_text(
        "# AI Tutor knowledge base: start here\n\n"
        "- `raw/docs/<source>/...md`: the real pages (ground truth). Cite their public URL, never this path.\n"
        "- `wiki/`: navigation pages like this one (never cited).\n"
        "- `generated/`: indexes for exact lookups.\n\n"
        f"## Sources\n\n{source_lines}\n\n## Topics\n\n" + "\n".join(topic_lines) + "\n\n"
        "## Exact lookups\n\n"
        "- Class or function name: `grep -n -m 20 LoraConfig generated/symbols.tsv`\n"
        "- Section headings: `grep -n -m 20 rank generated/headings.jsonl`\n"
        "- Page titles and URLs: `grep -n -m 20 quickstart generated/corpus_manifest.jsonl`\n",
        encoding="utf-8",
    )
    return len(documents)
