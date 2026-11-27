"""Token bill (added in P11). The same arithmetic as the site's cost calculator (section 3.4). Decimal, no LLM.

Per question: (input tokens x input price x cache factor + output tokens x output price) / 1,000,000, then x0.5 if batched.
Cache factor is 0.5 on input (cached input is billed at about half). Batch is 0.5 on the whole question.
Prices are the site's illustrative late-2025 USD per million tokens. Check the current price sheet before you quote one.
"""

from dataclasses import dataclass
from decimal import Decimal

MILLION = Decimal(1_000_000)
CACHE_FACTOR = Decimal("0.5")
BATCH_FACTOR = Decimal("0.5")
DAYS_PER_MONTH = 30


@dataclass(frozen=True)
class Tier:
    name: str
    input_per_million: Decimal
    output_per_million: Decimal


SMALL = Tier("small model", Decimal("0.25"), Decimal("2"))
FLAGSHIP = Tier("flagship model", Decimal("1.25"), Decimal("10"))
SINGLE_AGENT = (1606, 1045)  # (input, output) tokens per question, measured on the site (section 3.3)
AGENT_MEETING = (20373, 7575)  # AutoGen group chat, same task, same measurement


def cost_per_question(
    input_tokens: int, output_tokens: int, tier: Tier, cached: bool = False, batched: bool = False
) -> Decimal:
    input_factor = CACHE_FACTOR if cached else Decimal(1)
    raw = (
        Decimal(input_tokens) * tier.input_per_million * input_factor
        + Decimal(output_tokens) * tier.output_per_million
    ) / MILLION
    return raw * (BATCH_FACTOR if batched else Decimal(1))


def monthly_cost(
    questions_per_day: int,
    input_tokens: int,
    output_tokens: int,
    tier: Tier,
    cached: bool = False,
    batched: bool = False,
) -> Decimal:
    per_question = cost_per_question(input_tokens, output_tokens, tier, cached, batched)
    return per_question * questions_per_day * DAYS_PER_MONTH
