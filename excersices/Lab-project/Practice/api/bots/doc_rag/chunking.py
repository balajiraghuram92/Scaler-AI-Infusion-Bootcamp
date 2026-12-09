"""Heading-aware chunking with deterministic SHA-256 chunk IDs."""

import hashlib
import re
from dataclasses import dataclass

from bots.doc_rag.schemas import Chunk, SourceDoc

_HEADING = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")

# PATCH-POINT SA1-a: Tune chunk size & overlap for precision vs context continuity.
# Why: smaller chunks tighten vector match precision; overlap prevents splitting rules across boundaries.
# Trade-off: 600/100 chars (~120 tokens, ~17% overlap) fits short policy rules without burying key terms.
DEFAULT_MAX_CHARS = 600
DEFAULT_OVERLAP = 100


@dataclass(frozen=True)
class Section:
    heading_path: tuple[str, ...]
    text: str


def split_sections(markdown: str) -> list[Section]:
    sections: list[Section] = []
    stack: list[tuple[int, str]] = []
    body: list[str] = []
    path: tuple[str, ...] = ()

    def close_section() -> None:
        text = "\n".join(body).strip()
        if text:
            sections.append(Section(path, text))
        body.clear()

    in_fence = False
    for line in markdown.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
        match = None if in_fence else _HEADING.match(line)
        if match:
            close_section()
            level = len(match.group(1))
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, match.group(2)))
            path = tuple(title for _, title in stack)
        else:
            body.append(line)
    close_section()
    return sections


def window_text(text: str, max_chars: int, overlap: int) -> list[str]:
    if overlap >= max_chars:
        raise ValueError("overlap must be smaller than max_chars")
    pieces: list[str] = []
    start, n = 0, len(text)
    while start < n:
        end = min(start + max_chars, n)
        if end < n:
            cut = text.rfind(" ", start + 1, end)
            if cut > start:
                end = cut
        piece = text[start:end].strip()
        if piece:
            pieces.append(piece)
        if end >= n:
            break
        next_start = max(end - overlap, start + 1)
        space = text.find(" ", next_start, end)
        start = space + 1 if space != -1 else next_start
    return pieces


def make_chunk_id(tenant_id: str, doc_id: str, ordinal: int, text: str) -> str:
    raw = f"{tenant_id}|{doc_id}|{ordinal}|{text}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def chunk_document(
    doc: SourceDoc,
    max_chars: int = DEFAULT_MAX_CHARS,
    overlap: int = DEFAULT_OVERLAP,
) -> list[Chunk]:
    chunks: list[Chunk] = []
    for section in split_sections(doc.markdown):
        for piece in window_text(section.text, max_chars, overlap):
            ordinal = len(chunks)
            chunks.append(
                Chunk(
                    chunk_id=make_chunk_id(doc.tenant_id, doc.doc_id, ordinal, piece),
                    tenant_id=doc.tenant_id,
                    doc_id=doc.doc_id,
                    title=doc.title,
                    url=doc.url,
                    heading_path=list(section.heading_path),
                    ordinal=ordinal,
                    text=piece,
                    access=list(doc.access),
                    status=doc.status,
                )
            )
    return chunks
