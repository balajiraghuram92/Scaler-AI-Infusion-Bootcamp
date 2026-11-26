"""Read money facts from labelled document lines with a deterministic parser (no LLM)."""

from decimal import Decimal, InvalidOperation

from app.domain.money import to_cents

LABELS = {
    "Parts (covered)": "parts_covered",
    "Labour": "labour",
    "Accessories (excluded)": "excluded_total",
}
REQUIRED = tuple(LABELS.values())


class ExtractionError(ValueError):
    """A required fact is missing, malformed, or two documents disagree."""


def extract_facts(documents: list[dict]) -> dict[str, str]:
    """Return {fact: '12345.00'}. Each document is a dict with 'doc_id' and 'text'."""
    facts: dict[str, str] = {}
    for doc in documents:
        for raw_line in doc["text"].splitlines():
            if ":" not in raw_line:
                continue
            label, value = (part.strip() for part in raw_line.split(":", 1))
            key = LABELS.get(label)
            if key is None:
                continue
            try:
                parsed = Decimal(value)
                if not parsed.is_finite():
                    raise InvalidOperation(value)
                amount = str(to_cents(parsed))
            except InvalidOperation as exc:
                raise ExtractionError(f"bad amount in {doc['doc_id']}: {label}") from exc
            if key in facts and facts[key] != amount:
                raise ExtractionError(f"documents disagree on {key}")
            facts[key] = amount
    missing = [key for key in REQUIRED if key not in facts]
    if missing:
        raise ExtractionError(f"missing facts: {missing}")
    return facts
