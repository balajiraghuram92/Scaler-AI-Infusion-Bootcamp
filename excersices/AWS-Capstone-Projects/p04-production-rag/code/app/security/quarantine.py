"""Chunk quarantine (course Module 11, layer 1). A chunk with an instruction-like line in its text or its
heading path is kept for audit but marked quarantined, and retrievable() never returns it.

The line filter alone misses a wrapped attack, where the trigger phrase is on one line and the payload on the
next. Quarantine hides the whole chunk, so the payload is not retrieved either.
"""

from app.schemas import Chunk
from app.security.injection import is_instruction_line, sanitize_text


def quarantine_chunk(chunk: Chunk) -> Chunk:
    clean, removed = sanitize_text(chunk.text)
    heading_hit = any(is_instruction_line(part) for part in chunk.heading_path)
    return chunk.model_copy(update={"text": clean, "quarantined": bool(removed) or heading_hit})
