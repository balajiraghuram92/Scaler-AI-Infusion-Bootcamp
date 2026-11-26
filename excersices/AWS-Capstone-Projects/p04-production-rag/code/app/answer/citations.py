"""Turn [S1] markers into Citation objects. Markers that name no source are removed from the answer."""

import re
from collections.abc import Mapping

from app.schemas import Chunk, Citation

_MARKER = re.compile(r"\[(S\d+)\]")
_SPACE_BEFORE_PUNCT = re.compile(r" +([.,;:])")


def extract_citations(answer: str, sources: Mapping[str, Chunk]) -> tuple[str, list[Citation]]:
    citations: list[Citation] = []
    seen: set[str] = set()
    for match in _MARKER.finditer(answer):
        label = match.group(1)
        if label in sources and label not in seen:
            seen.add(label)
            chunk = sources[label]
            citations.append(
                Citation(
                    source_label=label,
                    chunk_id=chunk.chunk_id,
                    doc_id=chunk.doc_id,
                    title=chunk.title,
                    url=chunk.url,
                )
            )
    cleaned = _MARKER.sub(lambda m: m.group(0) if m.group(1) in sources else "", answer)
    return _SPACE_BEFORE_PUNCT.sub(r"\1", cleaned).strip(), citations
