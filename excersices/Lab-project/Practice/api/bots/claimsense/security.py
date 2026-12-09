"""PII redaction (before any LLM call) and prompt-injection check for claimsense."""

import re
from collections import Counter

from bots.doc_rag.security import is_instruction_line, redact_pii, sanitize_text

_PLATE_RE = re.compile(r"\b[A-Z]{2}-\d{2}-[A-Z]{1,2}-\d{4}\b")


# PATCH-POINT SA7-b (PII redaction): Redact personal identifiers + vehicle plates BEFORE any LLM call.
# Reuses doc_rag Luhn/Verhoeff/email/phone/PAN/name redaction plus motor registration plates.
def redact_claim_text(text: str) -> tuple[str, dict[str, int]]:
    redacted, counts = redact_pii(text)
    plate_hits = 0

    def _mask_plate(_m: re.Match[str]) -> str:
        nonlocal plate_hits
        plate_hits += 1
        return "[PII_PLATE]"

    redacted = _PLATE_RE.sub(_mask_plate, redacted)
    total = Counter(counts)
    if plate_hits:
        total["PLATE"] += plate_hits
    return redacted, dict(total)


def scan_claim_injection(text: str) -> tuple[str, list[str]]:
    clean, removed = sanitize_text(text)
    return clean, removed


def has_injection(text: str) -> bool:
    return any(is_instruction_line(line) for line in text.splitlines())
