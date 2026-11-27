"""Turns page text into passages. One paragraph is one passage (a blank line separates paragraphs).

A paragraph longer than MAX_CHARS is cut into pieces of about that size, at word boundaries, and each
piece starts OVERLAP_CHARS before the end of the one before it, so a sentence cut at an edge is not lost.
Ids look like 'p2-c1': page 2, passage 1 on that page. A citation therefore shows where the text came from.
"""

import re

from app.retrieval.store import Passage

MAX_CHARS = 1500      # the site suggests 1,000 to 2,000 characters per chunk
OVERLAP_CHARS = 150
_PARAGRAPH_BREAK = re.compile(r"\n\s*\n")


def split_long(text: str, max_chars: int = MAX_CHARS, overlap: int = OVERLAP_CHARS) -> list[str]:
    """Cut one paragraph into pieces. A short paragraph comes back unchanged as one piece."""
    if max_chars < 1 or not 0 <= overlap < max_chars:
        raise ValueError("need max_chars >= 1 and 0 <= overlap < max_chars")
    pieces: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        if end < len(text):
            cut = text.rfind(" ", start + 1, end)  # break at the last space inside the window
            if cut > start:
                end = cut
        piece = text[start:end].strip()
        if piece:
            pieces.append(piece)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)  # always move forward, even for tiny windows
    return pieces


def chunk_pages(pages: list[str], source: str) -> list[Passage]:
    passages: list[Passage] = []
    for page_no, page_text in enumerate(pages, start=1):
        paragraphs = [" ".join(part.split()) for part in _PARAGRAPH_BREAK.split(page_text)]
        pieces = [piece for text in paragraphs if text for piece in split_long(text)]
        for n, text in enumerate(pieces, start=1):
            passages.append(
                Passage(passage_id=f"p{page_no}-c{n}", source=source, text=text, page=page_no)
            )
    return passages
