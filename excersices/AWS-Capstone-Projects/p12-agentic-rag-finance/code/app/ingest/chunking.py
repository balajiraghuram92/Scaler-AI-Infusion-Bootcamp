"""Split a policy into chunks. Paragraphs are packed up to a size cap; a heading stays with the paragraph under it."""

from app.config import CHUNK_MAX_CHARS
from app.schemas import Chunk, Document


def _paragraphs(text: str) -> list[str]:
    """Split on blank lines and glue each markdown heading onto the paragraph that follows it."""
    paras: list[str] = []
    carry = ""
    for raw in text.split("\n\n"):
        para = raw.strip()
        if not para:
            continue
        if para.startswith("#"):
            carry += para + "\n"
            continue
        paras.append(carry + para)
        carry = ""
    if carry:
        paras.append(carry.strip())
    return paras


def _hard_split(text: str, max_chars: int) -> list[str]:
    """Cut one oversized paragraph into windows no longer than max_chars."""
    return [text[i : i + max_chars] for i in range(0, len(text), max_chars)]


def chunk_document(doc: Document, max_chars: int = CHUNK_MAX_CHARS) -> list[Chunk]:
    if max_chars < 50:
        raise ValueError("max_chars must be at least 50")
    pieces: list[str] = []
    buf = ""
    for para in _paragraphs(doc.text):
        if len(para) > max_chars:
            if buf:
                pieces.append(buf)
                buf = ""
            pieces.extend(_hard_split(para, max_chars))
            continue
        candidate = f"{buf}\n\n{para}" if buf else para
        if len(candidate) <= max_chars:
            buf = candidate
        else:
            pieces.append(buf)
            buf = para
    if buf:
        pieces.append(buf)
    return [
        Chunk(
            chunk_id=f"{doc.doc_id}#{n}",
            doc_id=doc.doc_id,
            title=doc.title,
            domain=doc.domain,
            text=piece.strip(),
        )
        for n, piece in enumerate(pieces, start=1)
    ]


def chunk_corpus(docs: list[Document], max_chars: int = CHUNK_MAX_CHARS) -> list[Chunk]:
    return [chunk for doc in docs for chunk in chunk_document(doc, max_chars)]
