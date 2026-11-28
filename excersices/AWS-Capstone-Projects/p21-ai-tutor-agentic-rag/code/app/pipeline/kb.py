"""Step 3: the knowledge base on disk, in three layers.

raw/       one markdown file per page, with title, url, source and doc_id in frontmatter (ground truth)
generated/ corpus_manifest.jsonl (path -> title and url), headings.jsonl (line numbers), symbols.tsv
wiki/      navigation pages, written by wiki.py. Never cited.

The whole folder is rebuilt on every run, so re-running never needs manual cleanup.
Line numbers in generated/ match the raw files, so `sed -n START,ENDp` lands on the heading.
"""

import json
import re
import shutil
from pathlib import Path

from app.docs_config import KB_DIR
from app.pipeline.clean import HEADING_RE, is_fence

SYMBOL_RE = re.compile(r"`([A-Za-z_][A-Za-z0-9_.]*)`")
DEF_RE = re.compile(r"^\s*(?:class|def)\s+([A-Za-z_][A-Za-z0-9_]*)")


def is_symbol(name: str) -> bool:
    """Names worth an exact lookup: CamelCase, snake_case, or a capitalised class name."""
    return len(name) >= 3 and (
        name[0].isupper() or "_" in name or any(c.isupper() for c in name[1:])
    )


def frontmatter(doc: dict) -> str:
    return (
        "---\n"
        f"title: {json.dumps(doc['title'], ensure_ascii=False)}\n"
        f"url: {doc['url']}\n"
        f"source: {doc['source']}\n"
        f"doc_id: {doc['doc_id']}\n"
        "---\n\n"
    )


def outline(raw_text: str) -> list[tuple[int, str]]:
    """(line number, heading) for H2+ headings outside code fences, numbered as in the file."""
    found: list[tuple[int, str]] = []
    in_fence = False
    for number, line in enumerate(raw_text.splitlines(), start=1):
        if is_fence(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = HEADING_RE.match(line)
        if match and len(match.group(1)) >= 2:
            found.append((number, match.group(2).strip()))
    return found


def extract_symbols(raw_text: str) -> set[str]:
    """Backticked identifiers in prose, and class or def names inside code blocks."""
    names: set[str] = set()
    in_fence = False
    for line in raw_text.splitlines():
        if is_fence(line):
            in_fence = not in_fence
            continue
        if in_fence:
            match = DEF_RE.match(line)
            if match:
                names.add(match.group(1))
        else:
            names.update(name for name in SYMBOL_RE.findall(line) if is_symbol(name))
    return names


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def build_kb(documents: list[dict], kb_dir: Path = KB_DIR) -> dict[str, int]:
    """Write raw/ and generated/ from scratch. Returns counts for the log line."""
    if kb_dir.exists():
        shutil.rmtree(kb_dir)
    generated = kb_dir / "generated"
    generated.mkdir(parents=True)
    manifest: list[dict] = []
    headings: list[dict] = []
    symbols: set[tuple[str, str]] = set()
    for doc in documents:
        rel = f"raw/docs/{doc['doc_id']}.md"
        raw_text = frontmatter(doc) + doc["text"] + "\n"
        path = kb_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(raw_text, encoding="utf-8")
        found = outline(raw_text)
        headings.extend({"path": rel, "line": number, "heading": title} for number, title in found)
        symbols.update((name, rel) for name in extract_symbols(raw_text))
        manifest.append({
            "path": rel,
            "title": doc["title"],
            "url": doc["url"],
            "source": doc["source"],
            "doc_id": doc["doc_id"],
            "headings": len(found),
        })
    _write_jsonl(generated / "corpus_manifest.jsonl", manifest)
    _write_jsonl(generated / "headings.jsonl", headings)
    lines = "".join(f"{name}\t{path}\n" for name, path in sorted(symbols))
    (generated / "symbols.tsv").write_text(lines, encoding="utf-8")
    return {"pages": len(manifest), "headings": len(headings), "symbols": len(symbols)}
