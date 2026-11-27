"""Heading-aware markdown chunking with word overlap. Pure Python, no I/O.

Fix (26 Nov 2026 audit, P21): lines inside a ``` code fence are never treated as titles or
quotes. A '# comment' in a code block is kept, and a '## ' line inside a fence does not start
a section. A fenced code block is emitted as one whole chunk, so no word window splits a fence.
"""

from __future__ import annotations

from dataclasses import dataclass

DEFAULT_MAX_WORDS = 150
DEFAULT_OVERLAP_WORDS = 25


@dataclass(frozen=True)
class Chunk:
    source: str   # file name, for example lesson-02-cutting-stones.md
    section: str  # H2 heading text, made unique within the file
    window: int   # index of this window inside the section
    text: str

    @property
    def chunk_id(self) -> str:
        return f"{self.source}::{self.section}::{self.window}"


def _is_fence(line: str) -> bool:
    return line.lstrip().startswith("```")


def split_sections(markdown: str) -> list[tuple[str, str]]:
    """Return (heading, body) pairs.

    Each H2 outside a code fence starts a section. Text before the first H2 is 'Introduction'.
    H1 titles and blockquotes outside fences are dropped. The heading is kept at the top of
    its body, so heading words can match a keyword query.
    """
    sections: list[tuple[str, str]] = []
    heading = "Introduction"
    lines: list[str] = []
    in_fence = False
    for line in markdown.splitlines():
        if _is_fence(line):
            in_fence = not in_fence
            lines.append(line)
        elif not in_fence and line.startswith("## "):
            sections.append((heading, "\n".join(lines)))
            heading = line[3:].strip()
            lines = [heading]
        elif not in_fence and line.startswith(("# ", ">")):
            continue
        else:
            lines.append(line)
    sections.append((heading, "\n".join(lines)))
    return sections


def split_fences(body: str) -> list[tuple[bool, str]]:
    """(is_code, text) pieces of one section. Each fenced block is one piece, never cut."""
    pieces: list[tuple[bool, str]] = []
    buf: list[str] = []
    in_fence = False
    for line in body.split("\n"):
        if _is_fence(line):
            if in_fence:  # closing fence
                buf.append(line)
                pieces.append((True, "\n".join(buf)))
                buf, in_fence = [], False
            else:         # opening fence: the prose before it is one piece
                if buf:
                    pieces.append((False, "\n".join(buf)))
                buf, in_fence = [line], True
        else:
            buf.append(line)
    if buf:
        pieces.append((in_fence, "\n".join(buf)))
    return pieces


def chunk_markdown(
    source: str,
    markdown: str,
    max_words: int = DEFAULT_MAX_WORDS,
    overlap_words: int = DEFAULT_OVERLAP_WORDS,
) -> list[Chunk]:
    """Split one markdown file into overlapping word windows per section.

    Prose is windowed by words. A fenced code block is one chunk, even when it is long.
    """
    if max_words <= 0 or overlap_words < 0:
        raise ValueError("max_words must be positive and overlap_words must not be negative")
    if overlap_words >= max_words:
        raise ValueError("overlap_words must be smaller than max_words")

    step = max_words - overlap_words
    chunks: list[Chunk] = []
    seen: dict[str, int] = {}
    for heading, body in split_sections(markdown):
        if not body.split():
            continue
        seen[heading] = seen.get(heading, 0) + 1
        label = heading if seen[heading] == 1 else f"{heading} ({seen[heading]})"
        window = 0
        for is_code, piece in split_fences(body):
            if is_code:
                chunks.append(Chunk(source=source, section=label, window=window, text=piece))
                window += 1
                continue
            words = piece.split()
            for start in range(0, len(words), step):
                piece_words = words[start : start + max_words]
                chunks.append(
                    Chunk(source=source, section=label, window=window, text=" ".join(piece_words))
                )
                window += 1
                if start + max_words >= len(words):
                    break
    return chunks
