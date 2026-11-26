# p08 Fundamental analysis: five agents in one analyst box (design)

Written 26 Nov 2026. A work assignment, done the learner's way. The company is fictional (Kestrel Components Ltd). Not investment advice.

## 1. Problem framing

A small team needs a one-page fundamental view of a company before a review meeting. The asker is a portfolio manager, played here by the learner. A good result has three properties. Every number can be reproduced from the statements by a test. The narrative reads well and cannot change a number or a stance. Missing or bad data gives a clear error for the affected lens, not a crash and not an invented figure.

## 2. Requirements

**Functional**

| # | Requirement |
|---|---|
| F1 | Accept one company payload: ticker, name, two or more fiscal years (target three), optional market data (share price, shares outstanding). |
| F2 | Compute margins, growth (CAGR), valuation multiples and a quality score in Python with `Decimal`. |
| F3 | Five agents: ratio, growth, valuation, risk and quality analysts, and a synthesis portfolio manager. |
| F4 | Run the four analysts in parallel (LangGraph fan-out), then the portfolio manager once (fan-in). |
| F5 | Each analyst returns a Pydantic `AnalystReport`: Python metrics plus an LLM narrative parsed from JSON text. |
| F6 | The portfolio manager receives all four reports and returns a `PortfolioView`: verdict, thesis, what would change the view. |
| F7 | Missing or invalid input returns error reports, does not crash, and makes no LLM call for a lens it cannot compute. |
| F8 | Every output carries the disclaimer: "Educational output on FICTIONAL data. Not investment advice." |
| F9 | A CLI prints the `PortfolioView` as JSON. |

**Non-functional (numbers to hold the design to)**

| # | Target | How we check it |
|---|---|---|
| N1 | Live run p95 at or below 12 s end to end (five LLM calls, four in parallel) | P6: time 20 live runs |
| N2 | Cost at or below US$0.01 per run | §11 estimate, then token counts from P6 |
| N3 | 100% of metric values match golden values; the LLM produces 0 numbers | Offline golden tests (P1, P2) |
| N4 | Same payload gives the same metrics and stances on every run | By construction (no randomness, no LLM in the maths); P6 compares two runs |
| N5 | One analyst's failure leaves the other reports unchanged | Offline tests (P5) |
| N6 | No real company data, keys or run history in the repo or in v1 | Review at P7 |
| N7 | Every test runs offline with a scripted fake chat model; no network, no `.env` | `pytest` with no keys set |

## 3. What we reuse from Trip Buddy

Trip Buddy (`excersices/Lab-project/Practice/`) is the pattern source. This project does not import from it.

| Trip Buddy part | Status here | Note |
|---|---|---|
| `core/llminfo.py`: `ChatAnthropic` and the env names `AZURE_HAIKU_ENDPOINT`, `AZURE_API_KEY`, `AZURE_HAIKU_MODEL_NAME` | changed | Renamed `get_llm`. Returns a chat model and raises `ValueError` when config is missing. No embeddings, because there is no retrieval here. |
| LangGraph `StateGraph` with typed state | changed | Adds a list reducer for parallel writes and fan-out edges. No `interrupt()`, checkpointer or store. |
| Pydantic v2 contracts | reused (style) | New models: company input, analyst report, portfolio view. |
| FastAPI with an SSE router | not used | v1 is a CLI. |
| pgvector hybrid RAG and `eval_rag.py` | not used | There is no document corpus. |
| `prefs` and `memories` in the Store | not used | There is no per-user data. |
| Booking payload hash and `hmac.compare_digest` | not used | No side-effecting writes, so no approval step. |
| `user_id` from the authenticated request | not applicable | Single operator. The rule applies as soon as an API exists (§8). |

## 4. Decisions and trade-offs

| Decision | Alternatives | Chosen | Why |
|---|---|---|---|
| Agent framework | CrewAI, OpenAI Agents SDK, AutoGen | **LangGraph** | Explicit typed state, fan-in semantics, LangChain model classes, offline fakes. See ADR-001. |
| Who computes numbers | The LLM computes from the statements; Python | **Python only** | Arithmetic cannot be unit-tested in an LLM. Golden tests need exact values. See ADR-002. |
| Who sets the stance and verdict | LLM judgement; fixed rules | **Rules** | Stable and testable. Rewording a prompt cannot flip a view. |
| Structured output | `with_structured_output` or tool calling; JSON text parsed into Pydantic | **JSON text** | Works with any provider and with the scripted fake. See ADR-002. |
| Number type | `float`; `Decimal` | **`Decimal`** | Exact for ratios and money. Ratios rounded to 4 dp, multiples to 2 dp, ROUND_HALF_EVEN. |
| Fan-out mechanism | `Send` API (dynamic); fixed parallel edges | **Fixed parallel edges** | The four lenses are fixed. `Send` fits a variable number of workers. |
| CAGR on a negative start or end | Return 0 or a floor; raise | **Raise, then an error report** | A made-up rate is worse than a clear "cannot compute". |
| Analyst failure | Retry; crash; error report | **Error report, no retry in v1** | Isolation first. Retries with backoff and a cost cap come later. |
| Companies per run | Batch; one | **One** | Keeps the graph small. |
| Persistence | Postgres checkpointer and store; none | **None in v1** | One synchronous run needs no resume. Add the Trip Buddy pattern if that changes. |
| LLM provider | OpenAI-compatible; Azure OpenAI; Claude Haiku on Azure AI Foundry | **Claude Haiku on Azure AI Foundry** via `ChatAnthropic` | Same env names as Trip Buddy. The model name is config, so a swap is one env change. |

## 5. Architecture

```mermaid
flowchart LR
  IN[company JSON] --> P[prepare: Pydantic validation]
  P --> R[ratio_analyst]
  P --> G[growth_analyst]
  P --> V[valuation_analyst]
  P --> K[risk_quality_analyst]
  R --> PM[portfolio_manager]
  G --> PM
  V --> PM
  K --> PM
  PM --> OUT[PortfolioView JSON]
```

Components (all under `code/app/`):
- `schemas.py`: input contracts (`CompanyFinancials`, `YearStatement`, `MarketData`) and `MissingInputError`.
- `ratios.py`, `valuation.py`, `quality.py`: Decimal maths. Pure functions.
- `metrics.py`: one metric builder per analyst. Input is a validated company; output is named Decimals.
- `stance.py`: threshold rules that turn metrics into positive, neutral or negative.
- `prompts.py`: prompt text, including the `ROLE:` line that the test fake routes on.
- `narrative.py`: the LLM reply contract. JSON text parsed into Pydantic.
- `reports.py`: `AnalystReport`, `PortfolioView`, the disclaimer.
- `analysts.py`: one runner for the four analysts, and the `ANALYSTS` specs.
- `synthesis.py`: portfolio manager node. Score, verdict and thesis.
- `state.py`: `AnalysisState` TypedDict with the reports reducer.
- `graph.py`: `build_graph(llm)`, the only wiring.
- `core/llminfo.py`: `get_llm()`, the only place the provider is named.
- `cli.py`: reads a file, runs the graph, prints JSON.

## 6. State and contracts

Input (JSON; money as strings in USD millions):

```json
{
  "ticker": "KCMP",
  "name": "Kestrel Components Ltd (FICTIONAL)",
  "years": [
    {"fiscal_year": 2023, "revenue": "1000.00", "cost_of_sales": "600.00", "...": "..."},
    {"fiscal_year": 2024, "revenue": "1100.00", "...": "..."},
    {"fiscal_year": 2025, "revenue": "1210.00", "...": "..."}
  ],
  "market": {"as_of": "2025-12-31", "share_price": "30.00", "shares_outstanding": "100.00"}
}
```

Graph state (`state.py`):

```python
class AnalysisState(TypedDict, total=False):
    company: dict[str, Any]                                  # raw, untrusted payload
    financials: CompanyFinancials | None                     # set by prepare
    input_error: str | None                                  # set by prepare
    reports: Annotated[list[AnalystReport], operator.add]    # four parallel writes
    portfolio: PortfolioView                                 # set by the portfolio manager
```

Analyst output (`AnalystReport`): `role`, `title`, `status` ("ok" or "error"), `stance`, `metrics` (Decimal values), `narrative`, `key_points`, `error`.

Portfolio output (`PortfolioView`): `ticker`, `company`, `verdict` ("constructive", "mixed", "cautious" or "incomplete"), `score` (sum of +1, 0, -1), `complete`, `reports` (four, in fixed order), `thesis`, `what_would_change_our_mind`, `pm_error`, `disclaimer`.

LLM reply contracts (JSON text only):
- Analyst: `{"narrative": str (1 to 1200 characters), "key_points": [1 to 5 strings]}`.
- Portfolio manager: `{"thesis": str (up to 1500 characters), "what_would_change_our_mind": [1 to 5 strings]}`.

Verdict rule: any analyst in error gives "incomplete". Otherwise a score of 2 or more is "constructive", -2 or less is "cautious", and anything else is "mixed".

## 7. Data and memory

- No database. The input is one JSON file per run. The fixtures under `code/tests/fixtures/` are the only seed data, and they are fictional.
- State lives in one process for one run. Nothing is written back.
- No `user_id`: there is one operator and no login. If an API is added, the caller's identity comes only from the authenticated request, never from the LLM, and every per-user query filters on it (AGENTS invariant).
- Retention: the company file is the only input. The LLM provider receives the metrics and the company name. Check the provider's data terms before you use real company data.

## 8. Security and isolation

- **Validation.** `CompanyFinancials` checks types, ranges (debt, cash and interest at least 0; price and shares above 0), order (unique ascending years) and length (name up to 120 characters). A bare JSON number for money is refused, because `json.loads` would make it a float first. Invalid input becomes `input_error`.
- **The LLM sets no numbers, stances, verdicts or tickers.** All of them are computed in Python. The LLM output is text only, parsed by a strict Pydantic model.
- **Prompt injection.** The company name and the payload are untrusted text. The name appears in the user prompt as data. No tools are bound, so the model cannot call anything. Residual risk: a crafted name could bias the narrative. The stance and verdict stay fixed by rules, and a narrative check is an open question (§12).
- **Secrets.** The code reads the env var names listed in `.env.example`. It never prints values. `.env` stays at the repo root and out of git.
- **Disclaimer.** Every `PortfolioView` carries it, and the code README says it.

## 9. Failure modes

| Failure | Handling | Test that proves it |
|---|---|---|
| Missing or partial company payload | `prepare` sets `input_error`; four error reports; no LLM call; verdict "incomplete" | `test_graph::test_missing_input_gives_four_error_reports_and_no_llm_calls` |
| Market data missing | Valuation error only; the other three run | `test_graph::test_missing_market_data_fails_only_the_valuation_analyst` |
| Years out of order or duplicated | Validation error at `prepare` | `test_metrics_stance::test_years_must_be_ascending` |
| Negative EPS (CAGR undefined) | Growth error report, not an invented rate | `test_metrics_stance::test_negative_eps_makes_eps_cagr_undefined` |
| Zero or negative denominator (equity, revenue, EBITDA, net income) | `ValueError` becomes an error report for that lens | `test_ratios::test_divide_refuses_zero_denominator`, `test_ratios::test_fcf_conversion_refuses_a_loss` |
| LLM replies with prose, not JSON | Parse fails; error report for that analyst | `test_graph::test_bad_json_from_one_analyst_is_an_error_report`, `test_narrative::test_rejects_prose_instead_of_json` |
| LLM provider raises (one analyst) | Error report; others unaffected | `test_graph::test_provider_exception_in_one_analyst_is_isolated` |
| Portfolio manager call fails | Rule-based view kept; `pm_error` set | `test_graph::test_pm_provider_failure_keeps_the_rule_based_view` |
| Money maths drift (float rounding) | `Decimal` throughout; ROUND_HALF_EVEN at output | `test_ratios::test_rounding_is_half_even`, golden tests |
| Money sent as a bare JSON number (a float before `Decimal`) | `DecimalStr` refuses a float; `prepare` sets `input_error` | `test_metrics_stance::test_money_as_a_json_number_is_refused` |
| Double run or restart | No state is written; a rerun gives the same numbers | P6: two CLI runs compared |
| Cross-user access | Not applicable in v1 (no users) | Re-open when an API is added |
| Provider timeout on a live call | Not covered offline. Later phase adds a per-call timeout and a retry cap | Open (§12) |

## 10. Evaluation plan

**Offline (pytest, every run, no network)**
- Golden values: ratios to 4 dp, multiples to 2 dp, quality to 1 dp. Values come from the fixture and from hand-worked inputs.
- Fan-out: each analyst is called once and the portfolio manager once (counted by the scripted fake).
- Synthesis: the portfolio manager's prompt contains all four analyst reports.
- Failure cases from §9.
- Target: all green, under 5 s.

**Live (later, needs keys, not in the offline suite)**
- Ten synthetic companies with hand-computed metrics, stored as fixture JSON. Target: 0 numeric mismatches in metric output.
- Narrative agreement: each narrative agrees with its stance, checked by a rubric or a small judge chosen in P6. Target: at least 9 of 10.
- Narrative numbers: no number in a narrative that is absent from the metrics. Target: 0 unexplained numbers, once the check exists (§12).
- Portfolio manager cites all four analysts: 10 of 10.

## 11. Cost and latency budget

Calls per run: four analysts plus one portfolio manager, so five.

| Call | Input tokens (estimate) | Output tokens (estimate) |
|---|---|---|
| Each analyst (times 4) | about 600 (system 180, metrics and stance 300, rules 120) | about 150 |
| Portfolio manager | about 1,200 (four reports) | about 250 |
| Run total | about 3,600 | about 850 |

Cost: the price is a placeholder of US$1 per million input tokens and US$5 per million output tokens, a Haiku-class list price. Check the current Azure price sheet before you quote it. At those rates a run costs about 3,600 x US$1/M + 850 x US$5/M, which is about US$0.008. That is under the N2 target of US$0.01.

Latency: prepare and maths take under 50 ms. The four analysts run in parallel, so their wait is the slowest one, about 2 to 4 s. The portfolio manager call follows, about 3 to 6 s. The expected p50 is 6 to 8 s, and the p95 target is 12 s (N1). Measure in P6. Do not trust this estimate.

## 12. Open questions

1. **Number check.** Should the code flag narrative numbers that are not in the metrics? Draft idea: pull the numbers out of the narrative and compare them with the metric values. Flag them and do not block the run.
2. **Real data.** Which licensed source replaces the fixture? How are its currency and fiscal calendar handled?
3. **Stance thresholds.** Are the teaching thresholds sensible across sectors? Banks and insurers need different ratios.
4. **Retries and timeouts.** How many retries per analyst, with what backoff, and what cost cap?
5. **Verdict rule.** Should "incomplete" still show a partial verdict?
6. **PM inputs.** Should the portfolio manager also see the raw metrics, or only the analyst reports?
7. **Hosting.** Stay a CLI, or add a FastAPI router like Trip Buddy's? An API brings the `user_id` rules into scope.

## 13. Four senior interview questions

1. **Why does the LLM never compute a ratio, and how would you prove the narrative did not drift from the numbers?**
   Hint: deterministic metrics with golden tests; the LLM gets the numbers as input only. A narrative number check and a judge are the next layers.
2. **Why LangGraph for this job, and when would you pick CrewAI instead?**
   Hint: explicit typed state, reducers and fan-in; LangChain model classes; offline fakes. CrewAI suits role-play crews with little branching. See ADR-001.
3. **One analyst's model call times out. What does the user see, and what does the system cost you?**
   Hint: an error report for that lens; verdict "incomplete"; no silent retry without a cap, because retries multiply latency and cost. Talk about per-call timeouts.
4. **Why `Decimal` for ratios, and what do you do with a CAGR on negative earnings?**
   Hint: float drift and rounding in golden tests; ROUND_HALF_EVEN. CAGR is undefined, so raise and report. Do not invent a rate.
