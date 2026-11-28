# p08 Fundamental analysis: five-lens analyst (code)

> **Not investment advice.** This is educational code on FICTIONAL company data (Kestrel Components Ltd, ticker KCMP). Nothing here recommends buying, selling or holding any security. Do not use it for a financial decision.

## What it does

You give it one company file: three fiscal years of statements, an optional share price with forward EPS, an optional peer block and optional news headlines. It:

1. Validates the file with Pydantic.
2. Computes margins, growth (CAGR), balance-sheet ratios, valuation multiples, a DCF value (bear, base and bull), a weighted peer premium, a stress test and a quality score in Python, using `Decimal`.
3. Runs five lenses in parallel (LangGraph fan-out): Ratio, Growth, Valuation (DCF and peers), Risk and Quality (stress test), and News and Sentiment. Each sets its stance by rule and asks the LLM for a short narrative.
4. Runs a portfolio manager once all five have finished (fan-in). It sets the verdict, the five-level labels and the rating (5 by 4 table) by rule, and asks the LLM for the thesis.
5. Prints a `PortfolioView` as JSON, or the text brief with `--brief`. `--trace` prints the finish order.

The LLM writes words only. Numbers, stances, labels and ratings come from Python. Missing or bad input produces error reports. The run does not crash.

## Layout

```
code/
  app/
    schemas.py  ratios.py  valuation.py  quality.py  metrics.py  stance.py
    dcf.py  peers.py  news.py  risk.py  verdicts.py  costs.py
    prompts.py  narrative.py  numbercheck.py  reports.py  state.py  analysts.py  synthesis.py
    graph.py  brief.py  cli.py  core/llminfo.py
  tests/
    conftest.py  fakes.py
    test_ratios.py  test_valuation_quality.py  test_metrics_stance.py  test_narrative.py
    test_extra_ratios.py  test_dcf.py  test_peers.py  test_news.py  test_numbercheck.py  test_analyst_retry.py
    test_risk.py  test_verdicts.py  test_graph.py  test_costs.py  test_cli.py  test_llm_timeout.py
    fixtures/kestrel_financials.json  fixtures/scripted_replies.json
  pytest.ini  requirements.txt  .env.example
```

Every `app/` module is under about 150 lines. Import order: each phase's tests import only modules from that phase or earlier (see `docs/PHASES.md`), so `pytest tests/test_ratios.py` collects on its own, and so does each later file once its phase exists.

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

## Live run (real LLM, six calls)

1. At the repo root, create `.env` from `code/.env.example` and fill in the three values. Never commit `.env`.
2. From `code/`, run:

```bash
python -m app.cli tests/fixtures/kestrel_financials.json
python -m app.cli --brief --trace tests/fixtures/kestrel_financials.json
```

Status: not run yet. The CLI is checked by hand only. The offline suite covers `cli.main` through an injected fake.

## Input file

Money is a JSON string in USD millions, for example `"1210.00"`, never a bare number. Fiscal years must be unique and ascending. The `market` block is optional: without it the valuation lens reports an error. `market.eps_forward` is optional. The `peers` block is optional: without it the valuation lens reports an error. `news` is optional: without it the news lens reports an error. Every other lens still runs. A rating is issued only when all five lenses are ok.

## Limits

- One company per run. One retry per lens (`analysts.MAX_ATTEMPTS = 2`), backoff 1 s then 2 s, a per-call LLM timeout (`LLM_TIMEOUT_S`, default 60 s), and no persistence. The SDK's own retries (`max_retries=2`) also apply, so a call can take about three timeouts.
- A ratio, CAGR, DCF or peer premium with a zero or negative denominator, or with a negative start, is reported as an error. It is never estimated.
- The DCF terminal growth never goes above 3%, and the discount rate must be above it.
- Narrative numbers are checked against the metrics (`app/numbercheck.py`), but words written as numbers and the portfolio manager's thesis are not.
- Stance, label and rating thresholds are teaching values, not calibrated for any sector. Our own choices (growth cap 6% to 12%, shrinking growth 3%, 10% discount when leverage and FCF both worsen, the sentiment recency rule, the risk bands, the 20% stress) are listed in `docs/DESIGN.md` §12 item 9.
- Live data (Yahoo Finance or a licensed feed), live peer lists and live headlines are not connected. See `docs/DESIGN.md` scope table rows 18, 32 and 41, and ADR-004.

## Not tested

No UI in this project. The live CLI run is manual only. No real market data is connected. No streaming, no run logs, no watchlist, no approval step (scope table rows 67 to 70 and 77).

## Fix pass (27 Nov 2026)

Scope from the site page was added to `docs/DESIGN.md` (92 rows). Code, tests and docs changed as follows. Nothing was run.

- `app/schemas.py`: balance-sheet fields, dividends, `MarketData.eps_forward`, `PeerMultiples`, `NewsItem`, and `CompanyFinancials.peers` and `news`.
- `app/ratios.py`: `PERCENT_PLACES` (1 dp).
- `app/metrics.py`: ROA, current and quick ratio; EV/revenue, dividend yield, payout, forward P/E; DCF bear, base and bull; upside; terminal share; peer premium; stress keys; `news_lens`.
- `app/dcf.py` (new): rule-based DCF inputs with reasons, five-year DCF, scenarios, upside.
- `app/peers.py` (new): weights 30/25/20/15/10, skip-and-rescale for missing multiples, cap at +/-100%.
- `app/news.py` (new): keyword scores, whole-word matching (fixes the "redefines" false alarm), themes, aggregate, five-level sentiment, confidence rule, clamp to 1 to 20 headlines.
- `app/risk.py` (new): stress test (revenue down 20%), cash runway, four-row risk register.
- `app/verdicts.py` (new): valuation scale and rank, combine rule with confidence, risk verdict, financial health, the 5 by 4 rating table, `labels_from_reports`.
- `app/stance.py`: `sentiment_stance`.
- `app/analysts.py`: the fifth lens (news and sentiment).
- `app/synthesis.py`, `app/reports.py`, `app/prompts.py`: labels, rating on the view, rating line in the PM prompt.
- `app/costs.py` (new): the site's token-bill arithmetic.
- `app/brief.py` (new): the site's brief layout, filled by code, with DCF inputs, risk register, themes, risk headlines and sources.
- `app/cli.py`: `--brief`, `--trace`, `make_llm` injection so the CLI is testable offline; usage error on unknown flags.
- `tests/fixtures/kestrel_financials.json` and `scripted_replies.json`: new fields, fictional peer block, six fictional headlines, a news reply.
- `tests/test_graph.py`: five lenses; rating and prompt-isolation tests; missing peers and no-news tests.
- `tests/` new: `test_extra_ratios.py`, `test_dcf.py`, `test_peers.py`, `test_news.py`, `test_risk.py`, `test_verdicts.py`, `test_costs.py`, `test_cli.py`.
- `docs/DESIGN.md`: scope table, updated requirements (F10 to F13, N8), decisions, architecture, contracts, failure modes, costs and open questions.
- `docs/PHASES.md`: P7 to P12 added; P12 is the retro; P13 is later work.
- `docs/REMEMBER.md`: five lenses, rules, limits.
- `docs/adr/ADR-001` and `ADR-002`: updates for the site's pieces and the labels rule. `ADR-003` (rules, not the LLM, for inputs and labels) and `ADR-004` (input file, not live market data) are new.

## Verify on first install

1. `python -m pytest --collect-only -q` lists every test file with no import errors.
2. `python -m pytest tests/test_ratios.py tests/test_valuation_quality.py -q` passes before any later phase exists (phase-by-phase check).
3. `python -m pytest -q` is green. Expect the hand-worked DCF value 30.92 to need a check by hand first if it fails (`tests/test_dcf.py::test_fixture_dcf_value_is_hand_worked`).
4. `python -m pytest tests/test_verdicts.py -q` shows 20 rating cells passing.
5. `python -m app.cli --brief tests/fixtures/kestrel_financials.json` with keys set prints the brief; it stays under 800 words.

## Closed in the 27 Nov open-items pass

- Hand check of the golden values. DCF per share 30.92 and peer premium 16.9 were re-worked by hand from the fixture. Both hold. The explicit PV in `tests/test_dcf.py` comment is 705.68, not 705.67. Steps: `docs/DESIGN.md` §12, "Hand check of the golden values".
- Narrative number check: `app/numbercheck.py` (new). A number the metrics do not hold fails that lens, and the other lenses still run. Tests: `tests/test_numbercheck.py`, and `tests/test_analyst_retry.py` (fixture narratives pass).
- One retry per lens in `app/analysts.py` (`MAX_ATTEMPTS = 2`) for a provider error, a bad JSON reply or a number miss. `tests/test_graph.py::test_provider_exception_in_one_analyst_is_isolated` now expects two calls.
- Stated choices (growth cap and floor, discount rule, peer weights and cap) are listed with their constants in `docs/DESIGN.md` §12 item 9. Sensitivity is not run.
- `docs/STAGES.md`: Stage 5.3 added. Line references for `analysts.py` and the DCF hand check updated.

## Remaining open items

| Item | Where |
|---|---|
| Words written as numbers are not checked; the PM thesis is not checked | DESIGN §12 item 1 |
| Live data source and field mapping | DESIGN §12 item 2, ADR-004, P13 stage 13.1 |
| Stance, label and rating thresholds per sector | DESIGN §12 item 3 |
| Live timeout behaviour and the SDK retry count (both untested live) | DESIGN §12 item 4, §9 |
| Sensitivity of our stated choices | DESIGN §12 item 9 |
| Peer median versus cap | DESIGN §12 item 8 |
| Our own choices need a sensitivity check | DESIGN §12 item 9, ADR-003 |
| Human approval of DCF inputs (`interrupt()`) and memory of past briefs | P13 stage 13.2 |
| `analyst_report` catches only `ValueError` and `ArithmeticError` around the maths | Unchanged from the first review; a deliberate choice to revisit |
| Fan-in works because all five lenses sit one step deep | Unchanged; a waiting edge would make "after all five" explicit |
| `cli.py` now takes an injected LLM factory | Fixed in the fix pass (`tests/test_cli.py`) |

Test run 27 Nov: 151 passed (fixed: tests/test_numbercheck.py fraction-as-percent case now builds its allowed list with allowed_values, the production path; the test had skipped the x100 step).

## Closed in the 28 Nov build pass

- Number words in the narrative check (`app/numbercheck.py`): zero to ninety-nine, checked only before a unit word. Test: `tests/test_numbercheck.py`.
- PM thesis check (`app/synthesis.py` `_thesis_numbers_missed`): a thesis number the metrics do not hold drops the thesis and sets `pm_error`. Test: `tests/test_thesis_check.py`.
- Exponential backoff (`app/retry.py`, base 1 s, doubling; sleep injectable; the suite sets base to 0). Test: `tests/test_analyst_retry.py`.
- Per-run USD cap (`app/budget.py`, default 0.05 USD at the small tier, checked before each call). Test: `tests/test_budget.py`.
- Sensitivity table for the stated DCF choices (`app/sensitivity.py`, table in `docs/DESIGN.md` section 12). Test: `tests/test_sensitivity.py`.
- Decisions for open items 1, 4 and 9 recorded in `docs/DESIGN.md` section 12.

Test run on 28 Nov: `pytest -q -p no:cacheprovider .` from `code/`, 173 passed.

## Fix pass (29 Nov 2026): per-call LLM timeout

- `app/core/llminfo.py`: `LLM_TIMEOUT_S` (seconds, default 60) read by `llm_timeout_seconds()` and passed to `ChatAnthropic(timeout=...)`. A value that is not a finite positive number raises `ValueError` with the variable name, before any client is built. Blank or unset uses 60. No silent fallback for a bad value.
- `.env.example`: `LLM_TIMEOUT_S=` added (name only).
- `tests/test_llm_timeout.py` (new, 16 tests): default and blank values, parsing, bad values, the value reaching the client (fake and the real `ChatAnthropic.default_request_timeout`), and fail-fast order. `load_dotenv` is stubbed so no `.env` is read.
- No tool timeout (`TOOL_TIMEOUT_S`): v1 makes no search or HTTP call; the payload is read from the file. It is added with the live fetch (DESIGN row 18).
- The SDK keeps its default `max_retries=2`, so a timed-out call can take up to about three timeouts before the analyst's own retry. Not run live.

Test run 29 Nov: `python -m pytest -q -p no:cacheprovider` from `code/`, 189 passed (173 before this pass plus 16).
