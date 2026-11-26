"""Cost cap per eval run. Money maths in Decimal. Token counts come from the provider, never from LLM text."""
from dataclasses import dataclass, field
from decimal import Decimal

TOKENS_PER_MILLION = Decimal(1_000_000)


class CostCapExceeded(RuntimeError):
    pass


@dataclass
class CostMeter:
    cap_usd: Decimal
    input_usd_per_mtok: Decimal
    output_usd_per_mtok: Decimal
    spent_usd: Decimal = field(default=Decimal("0"))

    def cost_of(self, input_tokens: int, output_tokens: int) -> Decimal:
        if input_tokens < 0 or output_tokens < 0:
            raise ValueError("token counts cannot be negative")
        billed = Decimal(input_tokens) * self.input_usd_per_mtok + Decimal(output_tokens) * self.output_usd_per_mtok
        return billed / TOKENS_PER_MILLION

    def record(self, input_tokens: int, output_tokens: int) -> Decimal:
        """Add one call to the running spend. Raises once the spend passes the cap."""
        self.spent_usd += self.cost_of(input_tokens, output_tokens)
        if self.spent_usd > self.cap_usd:
            raise CostCapExceeded(f"spent {self.spent_usd} USD, which is over the cap of {self.cap_usd} USD")
        return self.spent_usd
