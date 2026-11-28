"""The one visibility rule every store applies: access groups and document status.

A chunk is visible when the caller shares at least one access group with it, and, unless the caller
asks for archived versions, its document is active. A quarantined chunk (an instruction-like line at
ingest) is never visible, whoever asks. Stores call this before scoring, so a hidden chunk never reaches
the keyword index, the reranker or the prompt.
"""

from app.schemas import Chunk


def retrievable(chunk: Chunk, groups: frozenset[str], include_archived: bool = False) -> bool:
    if chunk.quarantined:
        return False
    if not include_archived and chunk.status != "active":
        return False
    return bool(groups & set(chunk.access))
