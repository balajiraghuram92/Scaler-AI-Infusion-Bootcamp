"""Mask applicant identifiers before they reach logs or traces. Applies to FICTIONAL data too, by habit."""
import hashlib
import logging
import re

APPLICANT_ID = re.compile(r"\bAPL-\d{6}\b")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
DOCUMENT_NUMBER = re.compile(r"\bP\d{7}\b")
REDACTED = "[redacted]"


def mask_applicant_id(applicant_id: str) -> str:
    """Stable, non-readable reference for one applicant. Unkeyed hash: see DESIGN.md open question 3."""
    digest = hashlib.sha256(applicant_id.encode("utf-8")).hexdigest()
    return f"case_{digest[:10]}"


def mask_text(text: str) -> str:
    text = APPLICANT_ID.sub(lambda match: mask_applicant_id(match.group(0)), text)
    text = EMAIL.sub(REDACTED, text)
    return DOCUMENT_NUMBER.sub(REDACTED, text)


class MaskingFilter(logging.Filter):
    """Attach to a handler. Formats the message, masks it, and drops the args."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = mask_text(record.getMessage())
        record.args = ()
        return True
