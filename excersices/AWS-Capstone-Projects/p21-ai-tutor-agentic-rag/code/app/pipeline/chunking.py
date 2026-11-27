"""Step 2b: heading-aware chunks that never split a code block (pure Python, no I/O).

A page is cut at markdown headings (H2 and deeper, outside code fences). Small neighbouring
pieces are packed together up to CHUNK_TOKENS. A prose section that is still too big is cut
at line boundaries. A fenced code block is never cut, even when it is bigger than the target.
search_text puts 'source > page title > heading' in front of the text, so the embedding and
BM25 both see where the text came from.
"""

from dataclasses import dataclass

from app.docs_config import CHUNK_TOKENS
from app.pipeline.clean import HEADING_RE, is_fence

MIN_CHUNK_TOKENS = 15


def count_tokens(text: str) -> int:
    """Rough token count: about 4 characters per token. Good enough for budgets."""
    return len(text) // 4 + 1


@dataclass(frozen=True)
class Section:
    heading: str  # "LoRA > Usage": the H2+ heading path, "" before the first H2
    text: str     # the heading line and its body, as written in the page


def _append(sections: list[Section], heading: str, lines: list[str]) -> None:
    body = "\n".join(lines).strip()
    if body:
        sections.append(Section(heading, body))


def split_sections(markdown: str) -> list[Section]:
    """Cut a page at H2+ headings that sit outside code fences. H1 lines stay in the body."""
    sections: list[Section] = []
    stack: list[tuple[int, str]] = []
    heading = ""
    lines: list[str] = []
    in_fence = False
    for line in markdown.splitlines():
        if is_fence(line):
            in_fence = not in_fence
        elif not in_fence:
            match = HEADING_RE.match(line)
            if match and len(match.group(1)) >= 2:
                _append(sections, heading, lines)
                level, title = len(match.group(1)), match.group(2).strip()
                while stack and stack[-1][0] >= level:
                    stack.pop()
                stack.append((level, title))
                heading = " > ".join(name for _, name in stack)
                lines = [line]
                continue
        lines.append(line)
    _append(sections, heading, lines)
    return sections


def _flush(units: list[str], buf: list[str]) -> None:
    text = "\n".join(buf).strip()
    if text:
        units.append(text)


def _units(text: str) -> list[str]:
    """Split a section into units. A fenced block is one unit; prose splits at blank lines."""
    units: list[str] = []
    buf: list[str] = []
    in_fence = False
    for line in text.split("\n"):
        if is_fence(line):
            if in_fence:  # closing fence: the code block is complete
                buf.append(line)
                _flush(units, buf)
                buf, in_fence = [], False
            else:         # opening fence: close the prose unit first
                _flush(units, buf)
                buf, in_fence = [line], True
        elif in_fence or line.strip():
            buf.append(line)
        else:             # blank line outside a fence ends a paragraph
            _flush(units, buf)
            buf = []
    _flush(units, buf)
    return units


def _split_big(units: list[str], target: int) -> list[str]:
    """Cut a prose unit that is still too big at line boundaries. Code units are never cut."""
    out: list[str] = []
    for unit in units:
        if count_tokens(unit) <= target or is_fence(unit.split("\n", 1)[0]):
            out.append(unit)
            continue
        current: list[str] = []
        for line in unit.split("\n"):
            if current and count_tokens("\n".join(current + [line])) > target:
                out.append("\n".join(current))
                current = []
            current.append(line)
        if current:
            out.append("\n".join(current))
    return out


def _pack(units: list[str], target: int) -> list[str]:
    chunks: list[str] = []
    current: list[str] = []
    size = 0
    for unit in units:
        cost = count_tokens(unit)
        if current and size + cost > target:
            chunks.append("\n\n".join(current))
            current, size = [], 0
        current.append(unit)
        size += cost
    if current:
        chunks.append("\n\n".join(current))
    return chunks


def pack_sections(sections: list[Section], target: int = CHUNK_TOKENS) -> list[tuple[str, str]]:
    """(heading, text) pairs. Neighbouring pieces merge while the result fits the target.

    A merged chunk keeps the heading of its first piece; each section's own heading line
    stays in its text, so the reader still sees it.
    """
    pieces: list[tuple[str, str]] = []
    for section in sections:
        for text in _pack(_split_big(_units(section.text), target), target):
            pieces.append((section.heading, text))
    merged: list[tuple[str, str]] = []
    for heading, text in pieces:
        if merged and count_tokens(merged[-1][1]) + count_tokens(text) <= target:
            merged[-1] = (merged[-1][0], merged[-1][1] + "\n\n" + text)
        else:
            merged.append((heading, text))
    return merged


def chunk_page(doc: dict, markdown: str, target: int = CHUNK_TOKENS) -> list[dict]:
    """Chunk rows for one page. `doc` needs doc_id, source, label, title and url."""
    rows: list[dict] = []
    for heading, text in pack_sections(split_sections(markdown), target):
        if count_tokens(text) < MIN_CHUNK_TOKENS:
            continue
        parts = [doc["label"], doc["title"], heading]
        rows.append({
            "chunk_id": f"{doc['doc_id']}#{len(rows)}",
            "doc_id": doc["doc_id"],
            "source": doc["source"],
            "title": doc["title"],
            "url": doc["url"],
            "heading": heading,
            "text": text,
            "search_text": " > ".join(p for p in parts if p) + "\n\n" + text,
            "tokens": count_tokens(text),
        })
    return rows
