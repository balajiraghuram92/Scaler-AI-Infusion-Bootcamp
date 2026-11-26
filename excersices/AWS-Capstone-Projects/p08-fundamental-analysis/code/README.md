# p08 Fundamental analysis: five-agent analyst (code)

> **Not investment advice.** This is educational code on FICTIONAL company data (Kestrel Components Ltd, ticker KCMP). Nothing here recommends buying, selling or holding any security. Do not use it for a financial decision.

## What it does

You give it one company file: three fiscal years of statements and an optional share price. It:

1. Validates the file with Pydantic.
2. Computes margins, growth (CAGR), valuation multiples and a quality score in Python, using `Decimal`.
3. Runs four analysts in parallel (LangGraph fan-out): Ratio, Growth, Valuation, and Risk and Quality. Each sets its stance by rule and asks the LLM for a short narrative.
4. Runs a portfolio manager once all four have finished (fan-in). It sets the verdict by rule and asks the LLM for the thesis.
5. Prints a `PortfolioView` as JSON.

The LLM writes words only. Numbers, stances and verdicts come from Python. Missing or bad input produces error reports. The run does not crash.

## Layout

```
code/
  app/
    schemas.py  ratios.py  valuation.py  quality.py  metrics.py  stance.py
    prompts.py  narrative.py  reports.py  state.py  analysts.py  synthesis.py
    graph.py  cli.py  core/llminfo.py
  tests/
    conftest.py  fakes.py  test_ratios.py  test_valuation_quality.py
    test_metrics_stance.py  test_narrative.py  test_graph.py
    fixtures/kestrel_financials.json  fixtures/scripted_replies.json
  pytest.ini  requirements.txt  .env.example
```

## Setup

Python 3.11 or newer.

```bash
cd code
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Offline tests (no network, no keys)

```bash
python -m pytest -q
```

The tests use a scripted fake chat model (`tests/fakes.py`) and the fictional fixtures. They do not read `.env`.

Status: written, not run yet. Run them, then record the result in the Evidence Ledger.

## Live run (real LLM, five calls)

1. At the repo root, create `.env` from `code/.env.example` and fill in the three values. Never commit `.env`.
2. From `code/`, run:

```bash
python -m app.cli tests/fixtures/kestrel_financials.json
```

Status: not run yet. The CLI is checked by hand only. It is not part of the offline suite.

## Input file

Money is a JSON string in USD millions, for example `"1210.00"`, never a bare number. Fiscal years must be unique and ascending. The `market` block is optional. Without it, the valuation analyst reports an error and the other three still run.

## Limits

- One company per run. No retries and no persistence.
- A ratio or CAGR with a zero or negative denominator, or with a negative start, is reported as an error. It is never estimated.
- Narrative numbers are not yet checked against the metrics.
- Stance thresholds are teaching values, not calibrated for any sector.

## Not tested

No UI in this project. The live CLI run is manual only. No real market data is connected.

## Review pass

Static review on 26 Nov 2026: every file in `app/` and `tests/` re-read for imports, names, golden values and doc agreement. Nothing was run.

Changes:
- `app/schemas.py`: money fields use `DecimalStr`, which refuses a JSON float before `Decimal` sees it (DESIGN §6: money as strings).
- `tests/test_metrics_stance.py`: exact golden asserts added for net margin, operating-margin change, EV, price/sales, FCF yield, EPS CAGR and FCF conversion, so every metric key has a golden value (DESIGN N3).
- `tests/test_metrics_stance.py`: `test_money_as_a_json_number_is_refused` added.
- `docs/PHASES.md`: P1 CAGR wording corrected; P2 golden stances listed for all four lenses; P6 marked (extra).
- `docs/REMEMBER.md`: framework criteria, error-scope and loss/negative-equity rules rewritten to match the code.
- `docs/DESIGN.md`: §8 money-as-string rule and §9 refusal row added.

Open issues (not fixed):
- `app/cli.py` has no offline test: `main` calls `get_llm()` directly. An injected LLM factory would fix it. Left for P6, because it changes the CLI's shape.
- `analyst_report` catches only `ValueError` and `ArithmeticError` around the maths. Any other exception still fails the whole run. This is deliberate, but it is a choice to review.
- Fan-in works because all four analysts sit one step deep. A waiting edge (`add_edge([...], PM)`) would make "after all four" explicit. Not changed.
- Narrative number check, retries and timeouts: DESIGN §12 items 1 and 4 (already open).
