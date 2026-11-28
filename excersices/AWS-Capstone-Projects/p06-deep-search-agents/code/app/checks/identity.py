"""Identity gate. A page counts only if it is about the company under research. Four anchors are checked in the text:
name, city, country and industry (one point each, so the score is a fraction of 4). A page on the official domain scores 1.0.
A look-alike (another company with a near name or domain) scores 0.0. A page that names another city from the company
profile (other_cities) scores 0.0: the same name and industry in another city is another company (ADR-006, 28 Nov decision).
Below IDENTITY_GATE the page is rejected, whatever its other scores. Identity is a gate, not a weight."""
import re

from app.schemas import EntityAnchor
from app.text import squash_all

IDENTITY_GATE = 0.5


def mentions(text: str, term: str) -> bool:
    """Whole-word and case-insensitive: 'Pune' does not match inside 'Punement'."""
    return re.search(r"(?<!\w)" + re.escape(term.casefold()) + r"(?!\w)", text.casefold()) is not None


def identity_score(url: str, text: str, entity: EntityAnchor, domain: str) -> float:
    if domain == entity.official_domain.lower():
        return 1.0
    blob = squash_all(url) + squash_all(text)
    if any(squash_all(item) in blob for item in entity.lookalikes if item.strip()):
        return 0.0
    if any(mentions(text, city) for city in entity.other_cities if city.strip()):
        return 0.0
    body = squash_all(text)
    anchors = [
        squash_all(entity.name) in body,
        squash_all(entity.city) in body,
        squash_all(entity.country) in body,
        any(squash_all(term) in body for term in entity.industry),
    ]
    return round(sum(anchors) / len(anchors), 3)


def is_identity_match(score: float) -> bool:
    return score >= IDENTITY_GATE


