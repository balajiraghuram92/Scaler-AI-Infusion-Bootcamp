"""Deterministic KYC rule checks. Pure Python: no LLM, no network."""
import difflib
import re
import unicodedata
from datetime import date
from typing import Any

from app.kyc.schemas import Applicant, RuleFinding

MINIMUM_AGE = 18
FUZZY_SANCTIONS_RATIO = 0.88


def normalize_text(value: str) -> str:
    """Fold accents to their base letters, lowercase, turn punctuation into spaces, collapse whitespace.

    NFKD splits "é" into "e" plus a combining accent; the ASCII encode then drops the accent.
    Without this step the regex turns "é" into a space, so "José" and "Jose" stop matching.
    """
    folded = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", folded.lower()).strip()


def age_on(dob: date, as_of: date) -> int:
    before_birthday = (as_of.month, as_of.day) < (dob.month, dob.day)
    return as_of.year - dob.year - int(before_birthday)


def check_age(applicant: Applicant, as_of: date) -> RuleFinding:
    age = age_on(applicant.date_of_birth, as_of)
    if age < MINIMUM_AGE:
        return RuleFinding(
            rule_id="age", status="fail",
            evidence=f"age {age} on {as_of.isoformat()} is below the minimum of {MINIMUM_AGE}",
        )
    return RuleFinding(rule_id="age", status="pass", evidence=f"age {age} meets the minimum of {MINIMUM_AGE}")


def check_document_expiry(applicant: Applicant, as_of: date) -> RuleFinding:
    expiry = applicant.document_expiry.isoformat()
    if applicant.document_expiry < as_of:
        return RuleFinding(
            rule_id="document_expiry", status="review", evidence=f"document expired on {expiry}",
        )
    return RuleFinding(rule_id="document_expiry", status="pass", evidence=f"document valid until {expiry}")


def check_sanctions(applicant: Applicant, sanctions: list[dict[str, Any]]) -> RuleFinding:
    name = normalize_text(applicant.full_name)
    for entry in sanctions:
        if name == normalize_text(entry["name"]):
            return RuleFinding(
                rule_id="sanctions", status="fail",
                evidence=f"exact name match to sanctions entry {entry['entry_id']}",
            )
    for entry in sanctions:
        ratio = difflib.SequenceMatcher(None, name, normalize_text(entry["name"])).ratio()
        if ratio >= FUZZY_SANCTIONS_RATIO:
            return RuleFinding(
                rule_id="sanctions", status="review",
                evidence=f"near name match to sanctions entry {entry['entry_id']} (similarity {ratio:.2f})",
            )
    return RuleFinding(rule_id="sanctions", status="pass", evidence="no sanctions name match")


def check_address(applicant: Applicant) -> RuleFinding:
    if normalize_text(applicant.declared_address) == normalize_text(applicant.document_address):
        return RuleFinding(rule_id="address_match", status="pass", evidence="declared address matches the document")
    return RuleFinding(
        rule_id="address_match", status="review", evidence="declared address differs from the document address",
    )


def run_rules(applicant: Applicant, *, as_of: date, sanctions: list[dict[str, Any]]) -> list[RuleFinding]:
    return [
        check_age(applicant, as_of),
        check_document_expiry(applicant, as_of),
        check_sanctions(applicant, sanctions),
        check_address(applicant),
    ]
