"""Heading-aware markdown chunking with word overlap. Pure Python, no I/O."""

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


def split_sections(markdown: str) -> list[tuple[str, str]]:
    """Return (heading, body) pairs.

    Each H2 starts a section. Text before the first H2 is 'Introduction'.
    H1 titles and blockquotes are dropped. The heading is kept at the top of
    its body, so heading words can match a keyword query.
    """
    sections: list[tuple[str, str]] = []
    heading = "Introduction"
    lines: list[str] = []
    for line in markdown.splitlines():
        if line.startswith("## "):
            sections.append((heading, "\n".join(lines)))
            heading = line[3:].strip()
            lines = [heading]
        elif line.startswith(("# ", ">")):
            continue
        else:
            lines.append(line)
    sections.append((heading, "\n".join(lines)))
    return sections


def chunk_markdown(
    source: str,
    markdown: str,
    max_words: int = DEFAULT_MAX_WORDS,
    overlap_words: int = DEFAULT_OVERLAP_WORDS,
) -> list[Chunk]:
    """Split one markdown file into overlapping word windows per section."""
    if max_words <= 0 or overlap_words < 0:
        raise ValueError("max_words must be positive and overlap_words must not be negative")
    if overlap_words >= max_words:
        raise ValueError("overlap_words must be smaller than max_words")

    step = max_words - overlap_words
    chunks: list[Chunk] = []
    seen: dict[str, int] = {}
    for heading, body in split_sections(markdown):
        words = body.split()
        if not words:
            continue
        seen[heading] = seen.get(heading, 0) + 1
        label = heading if seen[heading] == 1 else f"{heading} ({seen[heading]})"
        for window, start in enumerate(range(0, len(words), step)):
            piece = words[start : start + max_words]
            chunks.append(Chunk(source=source, section=label, window=window, text=" ".join(piece)))
            if start + max_words >= len(words):
                break
    return chunks
