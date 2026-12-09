"""Source-version hashing: a translation is stale when the source it was made from has changed."""

import hashlib
import unicodedata


def source_hash(text: str) -> str:
    """Return the SHA-256 of the NFC-normalised text, so visually identical strings hash the same."""
    normalised = unicodedata.normalize("NFC", text)
    return hashlib.sha256(normalised.encode("utf-8")).hexdigest()


def is_stale(translation_source_hash: str, current_source: str) -> bool:
    """True when the source text has changed since the translation was drafted (flag it, never overwrite)."""
    return translation_source_hash != source_hash(current_source)
