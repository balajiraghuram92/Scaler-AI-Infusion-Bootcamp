"""PII redaction: validated patterns only, placeholders by type, and known-answer check digits."""

from app.security.checksums import luhn_valid, verhoeff_check_digit, verhoeff_valid
from app.security.pii import redact_pii


def test_luhn_known_answer() -> None:
    assert luhn_valid("79927398713")  # the worked example in the Luhn literature
    assert not luhn_valid("79927398710")  # changing the check digit breaks it


def test_verhoeff_known_answer() -> None:
    assert verhoeff_check_digit("236") == "3"
    assert verhoeff_valid("2363")
    assert not verhoeff_valid("2364")


def _aadhaar(payload: str, valid: bool) -> str:
    check = verhoeff_check_digit(payload)
    return payload + (check if valid else str((int(check) + 1) % 10))


def test_valid_aadhaar_is_redacted_and_a_bad_check_digit_is_not() -> None:
    good = _aadhaar("23456789012", valid=True)
    bad = _aadhaar("23456789012", valid=False)
    text, counts = redact_pii(f"Aadhaar {good} and order {bad}.")
    assert "[PII_AADHAAR]" in text
    assert bad in text
    assert counts["AADHAAR"] == 1


def test_card_needs_a_luhn_valid_number() -> None:
    text, counts = redact_pii("Card 4111111111111111 saved; card 4111111111111112 typed wrong.")
    assert text.count("[PII_CARD]") == 1
    assert "4111111111111112" in text
    assert counts["CARD"] == 1


def test_indian_mobile_with_and_without_country_code() -> None:
    text, counts = redact_pii("Call +91 98765 43210 or 9876543210 after 6 pm.")
    assert text.count("[PII_PHONE]") == 2
    assert counts["PHONE"] == 2


def test_order_number_is_not_a_phone() -> None:
    text, counts = redact_pii("Order 1234567890 shipped.")
    assert text == "Order 1234567890 shipped."
    assert counts == {}


def test_email_and_pan_with_holder_type() -> None:
    text, counts = redact_pii("Mail priya.s@example.com. PAN ABCPE1234F. Other ABCXE1234F.")
    assert "[PII_EMAIL]" in text
    assert "[PII_PAN]" in text
    assert "ABCXE1234F" in text  # X is not a holder-type letter, so it is not a PAN
    assert counts["PAN"] == 1


def test_counts_hold_labels_not_values() -> None:
    _, counts = redact_pii("98765 43210 and priya.s@example.com")
    assert all(key.isupper() for key in counts)
    assert "priya" not in " ".join(counts.keys())


def test_a_name_after_an_honorific_is_redacted() -> None:
    text, counts = redact_pii("Dr. Priya Sharma approved the refund on the 3rd.")
    assert text == "[PII_NAME] approved the refund on the 3rd."
    assert counts["NAME"] == 1


def test_a_name_after_a_customer_label_is_redacted() -> None:
    text, counts = redact_pii("Customer: Ravi Kumar, order paid in full.")
    assert "Ravi Kumar" not in text
    assert counts["NAME"] == 1


def test_a_label_without_a_capitalised_name_is_not_redacted() -> None:
    text, counts = redact_pii("Name: returns policy applies to all items.")
    assert text == "Name: returns policy applies to all items."
    assert counts["NAME"] == 0
