"""Run all nine desk paradigms on one task, score each against the answer key, print a table.

Run with: python -m app.harness   (live run: needs code/.env, see code/README.md)
"""

from collections.abc import Callable
from decimal import Decimal

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel

from app.config import FIXTURE_PATH, PRICES_PATH, Prices, estimate_cost, load_prices
from app.core.fixture import answer_key, load_fixture, to_task
from app.core.llminfo import get_llm
from app.core.schemas import AnswerKey, Result, Score, Task
from app.core.scoring import score_answer
from app.paradigms import PARADIGMS

ModelFactory = Callable[[str], BaseChatModel]
LIVE_MAX_TOKENS = 800
SAMPLING_TEMPERATURE = 0.8  # self-consistency needs the five paths to differ (site 6.3)


class Row(BaseModel):
    result: Result
    score: Score
    cost: Decimal


def run_all(task: Task, key: AnswerKey, model_for: ModelFactory, prices: Prices) -> list[Row]:
    rows: list[Row] = []
    for name, run in PARADIGMS.items():
        model = model_for(name)  # outside the try: missing config stops the run before any LLM call
        try:
            result = run(task, model)
        except Exception as exc:  # one broken paradigm must not hide the other six
            result = Result(paradigm=name, answer=None, steps=[f"error: {type(exc).__name__}: {exc}"])
        score = score_answer(result.answer, key)
        cost = estimate_cost(result.input_tokens_estimate, result.output_tokens_estimate, prices)
        rows.append(Row(result=result, score=score, cost=cost))
    return rows


def format_table(rows: list[Row], prices: Prices) -> str:
    header = (
        f"{'paradigm':<18}{'total':>7}{'rank':>7}{'call':>7}{'llm':>5}"
        f"{'in_est':>8}{'out_est':>9}{'ms':>10}{'cost':>12}"
    )
    lines = [header, "-" * len(header)]
    for row in rows:
        result = row.result
        lines.append(
            f"{result.paradigm:<18}{row.score.total:>7.3f}{row.score.ranking:>7.3f}"
            f"{row.score.calls:>7.3f}{result.llm_calls:>5}"
            f"{result.input_tokens_estimate:>8}{result.output_tokens_estimate:>9}"
            f"{result.latency_ms:>10.1f}{str(row.cost):>12}"
        )
    lines.append(f"cost is in {prices.currency} per run. REFERENCE PRICES (decided 28 Nov, learner may change): {prices.label}")
    lines.append("in_est and out_est are ESTIMATES (characters / 4), not provider usage (ADR-003).")
    for row in rows:  # a failed paradigm shows as zeros, so name its first error here
        errors = [step for step in row.result.steps if step.startswith("error")]
        if errors:
            lines.append(f"{row.result.paradigm}: {errors[0]}")
    return "\n".join(lines)


def _live_model(name: str) -> BaseChatModel:
    if name == "self_consistency":
        return get_llm(max_tokens=LIVE_MAX_TOKENS, temperature=SAMPLING_TEMPERATURE)
    return get_llm(max_tokens=LIVE_MAX_TOKENS)


def main() -> int:
    fixture = load_fixture(FIXTURE_PATH)
    prices = load_prices(PRICES_PATH)
    rows = run_all(to_task(fixture), answer_key(fixture), _live_model, prices)
    print(format_table(rows, prices))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
