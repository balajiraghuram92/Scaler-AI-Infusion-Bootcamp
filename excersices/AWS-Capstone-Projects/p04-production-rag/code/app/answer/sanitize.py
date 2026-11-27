"""Answer-time sanitize: remove instruction-like lines from retrieved chunks before any model sees them.

Each removed line is logged with the trace id and the document id, never with the rest of the text.
"""

import logging

from app.obs import log_event
from app.schemas import Chunk
from app.security.injection import sanitize_text


def sanitize_chunks(tenant_id: str, chunks: list[Chunk], trace_id: str) -> tuple[list[Chunk], int]:
    cleaned: list[Chunk] = []
    stripped = 0
    for chunk in chunks:
        text, removed = sanitize_text(chunk.text)
        for line in removed:
            log_event(
                "injection_line_stripped",
                log_level=logging.WARNING,
                stage="answer",
                trace_id=trace_id,
                tenant_id=tenant_id,
                doc_id=chunk.doc_id,
                line=line,
            )
        stripped += len(removed)
        cleaned.append(chunk.model_copy(update={"text": text}))
    return cleaned, stripped
