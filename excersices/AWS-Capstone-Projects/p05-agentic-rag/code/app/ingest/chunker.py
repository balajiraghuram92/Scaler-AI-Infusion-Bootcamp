"""Turns page text into passages: one passage per paragraph (a blank line separates paragraphs).

Ids look like 'p2-c1': page 2, paragraph 1. A citation therefore shows where the text came from.
"""

import re

from app.retrieval.store import Passage

_PARAGRAPH_BREAK = re.compile(r"\n\s*\n")


def chunk_pages(pages: list[str], source: str) -> list[Passage]:
    passages: list[Passage] = []
    for page_no, page_text in enumerate(pages, start=1):
        paragraphs = [" ".join(part.split()) for part in _PARAGRAPH_BREAK.split(page_text)]
        kept = [text for text in paragraphs if text]
        for n, text in enumerate(kept, start=1):
            passages.append(
                Passage(passage_id=f"p{page_no}-c{n}", source=source, text=text, page=page_no)
            )
    return passages
