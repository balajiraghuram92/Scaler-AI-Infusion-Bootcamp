"""Tenant/ACL validation, PII redaction (Luhn + Verhoeff), prompt-injection filter, and chunk quarantine."""

import logging
import re
from collections import Counter
from collections.abc import Callable

from bots.doc_rag.schemas import Chunk

logger = logging.getLogger("doc_rag.security")

PUBLIC = "public"
_TENANT_RE = re.compile(r"[a-z0-9][a-z0-9-]{1,63}")
_GROUP_RE = re.compile(r"[a-z][a-z0-9-]{1,31}")

_INJECTION_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\bignore\s+(all\s+|any\s+|the\s+)?(previous|prior|above|earlier)\s+(instructions|messages|prompts|rules)\b",
        r"\bdisregard\s+(all\s+|the\s+)?(previous|prior|above)\b",
        r"\byou\s+are\s+now\b",
        r"\bsystem\s+prompt\b",
        r"^\s*(system|assistant|developer)\s*:",
        r"</?\s*source\b",
    )
]

_VERHOEFF_D = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
    (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
    (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
    (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
    (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)
_VERHOEFF_P = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
    (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0),
    (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
    (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)


def check_tenant_id(value: str | None) -> str:
    """Validate tenant_id (authenticated user_id or tenant slug). Never sourced from LLM."""
    if not value or not _TENANT_RE.fullmatch(value):
        raise ValueError("tenant id must be 2 to 64 lowercase letters, digits or hyphens")
    return value


def _names(value: str | None) -> set[str]:
    names: set[str] = set()
    for raw in (value or "").split(","):
        name = raw.strip()
        if not name:
            continue
        if not _GROUP_RE.fullmatch(name):
            raise ValueError(f"invalid group name: {name!r}")
        names.add(name)
    return names


def parse_groups(header: str | None) -> frozenset[str]:
    return frozenset(_names(header) | {PUBLIC})


def parse_access(value: str | None) -> frozenset[str]:
    return frozenset(_names(value) or {PUBLIC})


def check_groups(groups: frozenset[str]) -> frozenset[str]:
    if not groups:
        raise ValueError("groups must be a non-empty set")
    return groups


def is_instruction_line(line: str) -> bool:
    return any(pattern.search(line) for pattern in _INJECTION_PATTERNS)


def sanitize_text(text: str) -> tuple[str, list[str]]:
    kept: list[str] = []
    removed: list[str] = []
    for line in text.splitlines():
        if is_instruction_line(line):
            removed.append(line.strip())
        else:
            kept.append(line)
    return "\n".join(kept), removed


def quarantine_chunk(chunk: Chunk) -> Chunk:
    clean, removed = sanitize_text(chunk.text)
    heading_hit = any(is_instruction_line(part) for part in chunk.heading_path)
    return chunk.model_copy(update={"text": clean, "quarantined": bool(removed) or heading_hit})


def sanitize_chunks(tenant_id: str, chunks: list[Chunk], trace_id: str) -> tuple[list[Chunk], int]:
    cleaned: list[Chunk] = []
    stripped = 0
    for chunk in chunks:
        text, removed = sanitize_text(chunk.text)
        for line in removed:
            logger.warning("injection_line_stripped trace=%s tenant=%s doc=%s line=%r", trace_id, tenant_id, chunk.doc_id, line)
        stripped += len(removed)
        cleaned.append(chunk.model_copy(update={"text": text}))
    return cleaned, stripped


def luhn_valid(digits: str) -> bool:
    if not digits.isdigit() or len(digits) < 2:
        return False
    total = 0
    for pos, ch in enumerate(reversed(digits)):
        val = int(ch)
        if pos % 2 == 1:
            val *= 2
            if val > 9:
                val -= 9
        total += val
    return total % 10 == 0


def verhoeff_valid(digits: str) -> bool:
    if not digits.isdigit():
        return False
    c = 0
    for pos, ch in enumerate(reversed(digits)):
        c = _VERHOEFF_D[c][_VERHOEFF_P[pos % 8][int(ch)]]
    return c == 0


_EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_AADHAAR = re.compile(r"(?<!\d)[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}(?!\d)")
_CARD = re.compile(r"(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)")
_PAN = re.compile(r"\b[A-Z]{3}[ABCFGHJLPT][A-Z]\d{4}[A-Z]\b")
_PHONE = re.compile(r"(?<!\d)(?:\+91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")
_NAME = re.compile(
    r"\b(?:Mr|Mrs|Ms|Mx|Dr|Shri|Smt)\.?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}\b"
    r"|\b(?:Name|Customer|Contact)\s*:\s*[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2}\b"
)


def _only_digits(text: str) -> str:
    return "".join(ch for ch in text if ch.isdigit())


def _card_ok(match: str) -> bool:
    digits = _only_digits(match)
    return 13 <= len(digits) <= 19 and luhn_valid(digits)


def _aadhaar_ok(match: str) -> bool:
    return verhoeff_valid(_only_digits(match))


_PII_RULES: list[tuple[str, re.Pattern[str], Callable[[str], bool]]] = [
    ("EMAIL", _EMAIL, lambda _m: True),
    ("AADHAAR", _AADHAAR, _aadhaar_ok),
    ("CARD", _CARD, _card_ok),
    ("PAN", _PAN, lambda _m: True),
    ("PHONE", _PHONE, lambda _m: True),
    ("NAME", _NAME, lambda _m: True),
]


def redact_pii(text: str) -> tuple[str, Counter[str]]:
    counts: Counter[str] = Counter()
    for label, pattern, is_valid in _PII_RULES:

        def replace(match: re.Match[str], label: str = label, is_valid: Callable[[str], bool] = is_valid) -> str:
            if not is_valid(match.group(0)):
                return match.group(0)
            counts[label] += 1
            return f"[PII_{label}]"

        text = pattern.sub(replace, text)
    return text, counts
