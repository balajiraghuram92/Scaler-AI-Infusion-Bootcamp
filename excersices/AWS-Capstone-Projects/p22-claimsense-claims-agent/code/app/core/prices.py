"""LLM cost per claim in rupees. Plain Decimal; the rates are assumptions to check before quoting.

NOT CHECKED against a live price list in this pass. The USD rates are the DESIGN.md section 11 assumption
(US$1 per million input tokens, US$5 per million output). USD_TO_INR is an assumed rate. Replace both with the
provider's current price and today's rate before any cost is quoted (site target: under Rs. 2 per claim).
"""

from decimal import Decimal

from app.domain.money import to_cents

USD_TO_INR = Decimal("88")  # ASSUMPTION, not checked
USD_PER_MILLION_INPUT = Decimal("1")  # ASSUMPTION, DESIGN.md section 11
USD_PER_MILLION_OUTPUT = Decimal("5")  # ASSUMPTION, DESIGN.md section 11
ONE_MILLION = Decimal("1000000")


def cost_inr(input_tokens: int, output_tokens: int) -> Decimal:
    """Cost of one call (or the sum of several), rounded half up to paise. Negative token counts are refused."""
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("token counts cannot be negative")
    usd = (
        Decimal(input_tokens) * USD_PER_MILLION_INPUT + Decimal(output_tokens) * USD_PER_MILLION_OUTPUT
    ) / ONE_MILLION
    return to_cents(usd * USD_TO_INR)
