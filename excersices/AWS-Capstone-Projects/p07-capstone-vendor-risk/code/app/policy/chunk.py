"""Split a markdown policy into chunks: one chunk per heading section, long sections windowed with overlap.

Ids are deterministic: "<doc_id>#<section index>", with ".<piece>" added only when a section is windowed.
Headings stay out of chunk.text, so quotes are body text. They go into PolicyChunk.section, which the store searches.
"""

import re
from dataclasses import dataclass

from app.policy.store import PolicyChunk

_HEADING = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")


@dataclass(frozen=True)
class Section:
    heading_path: tuple[str, ...]
    text: str


def split_sections(markdown: str) -> list[Section]:
    """Start a new section at every heading. Lines inside fenced code are never headings. Empty sections are dropped."""
    sections: list[Section] = []
    stack: list[tuple[int, str]] = []
    body: list[str] = []
    path: tuple[str, ...] = ()
    in_fence = False

    def close() -> None:
        text = "\n".join(body).strip()
        if text:
            sections.append(Section(path, text))
        body.clear()

    for line in markdown.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
        match = None if in_fence else _HEADING.match(line)
        if match is None:
            body.append(line)
            continue
        close()
        level = len(match.group(1))
        while stack and stack[-1][0] >= level:
            stack.pop()
        stack.append((level, match.group(2)))
        path = tuple(title for _, title in stack)
    close()
    return sections


def window_text(text: str, max_chars: int, overlap: int) -> list[str]:
    """Cut text into pieces of at most max_chars, breaking on spaces. Each piece repeats the tail of the one before."""
    if overlap >= max_chars:
        raise ValueError("overlap must be smaller than max_chars")
    pieces: list[str] = []
    start, n = 0, len(text)
    while start < n:
        end = min(start + max_chars, n)
        if end < n:
            cut = text.rfind(" ", start + 1, end)
            if cut != -1:
                end = cut
        piece = text[start:end].strip()
        if piece:
            pieces.append(piece)
        if end >= n:
            break
        target = max(end - overlap, start + 1)  # always moves forward, so the loop ends
        space = text.find(" ", target, end)
        start = space + 1 if space != -1 else target
    return pieces


def chunk_policy(
    user_id: str, doc_id: str, markdown: str, *, max_chars: int = 600, overlap: int = 80
) -> list[PolicyChunk]:
    """Chunk one policy document. The same input gives the same ids and text every time."""
    if not user_id:
        raise ValueError("user_id is required")
    if not doc_id or "#" in doc_id:
        raise ValueError("doc_id must be non-empty and must not contain '#'")
    chunks: list[PolicyChunk] = []
    for number, section in enumerate(split_sections(markdown), start=1):
        label = " > ".join(section.heading_path)
        pieces = window_text(section.text, max_chars, overlap)
        for piece_no, piece in enumerate(pieces, start=1):
            suffix = f".{piece_no}" if len(pieces) > 1 else ""
            chunks.append(
                PolicyChunk(
                    chunk_id=f"{doc_id}#{number}{suffix}",
                    user_id=user_id,
                    doc_id=doc_id,
                    section=label,
                    text=piece,
                )
            )
    return chunks
