"""Prompt-injection handling. Retrieved text is data, never instructions.

Lines that try to give instructions, or that forge our source tags, are stripped and returned
so the caller can log them. The answer prompt also labels every source as untrusted.
"""

import re

_PATTERNS = [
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


def is_instruction_line(line: str) -> bool:
    return any(pattern.search(line) for pattern in _PATTERNS)


def sanitize_text(text: str) -> tuple[str, list[str]]:
    """Return (text without instruction-like lines, the lines that were removed)."""
    kept: list[str] = []
    removed: list[str] = []
    for line in text.splitlines():
        if is_instruction_line(line):
            removed.append(line.strip())
        else:
            kept.append(line)
    return "\n".join(kept), removed
