"""Step 2: read cleaned pages and write documents.jsonl and chunks.jsonl.

Re-runnable: both files are overwritten, so a rerun never needs manual cleanup.
Run from the code/ folder after step 1 (git sparse clone into data/docs/<source>/).
"""

import json
import re
from pathlib import Path

from app.docs_config import CHUNKS_FILE, DOCS_DIR, DOCUMENTS_FILE, SOURCES
from app.pipeline.chunking import chunk_page
from app.pipeline.clean import clean_markdown, page_title, page_url

DOC_SUFFIXES = {".md", ".mdx"}


def read_documents(docs_root: Path = DOCS_DIR, sources: dict = SOURCES) -> list[dict]:
    """One cleaned page per file, with its title, public URL and source label."""
    documents: list[dict] = []
    for key, cfg in sources.items():
        root = docs_root / key
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*")):
            if path.suffix not in DOC_SUFFIXES or not path.is_file():
                continue
            relative = path.relative_to(root).as_posix()
            if any(relative.startswith(prefix) for prefix in cfg["exclude"]):
                continue
            text = clean_markdown(path.read_text(encoding="utf-8"))
            if not text:
                continue
            documents.append({
                "doc_id": f"{key}/" + re.sub(r"\.mdx?$", "", relative),
                "source": key,
                "label": cfg["label"],
                "title": page_title(text, path),
                "url": page_url(key, relative, cfg["url_base"]),
                "relative": relative,
                "text": text,
            })
    return documents


def chunk_documents(documents: list[dict]) -> list[dict]:
    """Chunk rows for every page, in document order."""
    chunks: list[dict] = []
    for doc in documents:
        chunks.extend(chunk_page(doc, doc["text"]))
    return chunks


def count_pages(documents_file: Path = DOCUMENTS_FILE) -> dict[str, int]:
    """Page count per source, shown next to each checkbox in the UI."""
    counts = {key: 0 for key in SOURCES}
    if documents_file.exists():
        for line in documents_file.open(encoding="utf-8"):
            counts[json.loads(line)["source"]] += 1
    return counts


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def build_corpus(
    docs_root: Path = DOCS_DIR,
    documents_file: Path = DOCUMENTS_FILE,
    chunks_file: Path = CHUNKS_FILE,
    sources: dict = SOURCES,
) -> tuple[int, int]:
    """Write both files. Returns (page count, chunk count)."""
    documents = read_documents(docs_root, sources)
    chunks = chunk_documents(documents)
    _write_jsonl(documents_file, documents)
    _write_jsonl(chunks_file, chunks)
    return len(documents), len(chunks)
