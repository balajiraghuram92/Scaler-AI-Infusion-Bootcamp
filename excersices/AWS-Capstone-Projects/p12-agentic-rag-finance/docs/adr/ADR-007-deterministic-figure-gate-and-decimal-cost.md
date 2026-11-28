# ADR-007: A deterministic figure gate, claim faithfulness reported, and cost in Decimal

**Status:** Accepted (design). Untested.

## Context

The site says that in finance, a single unsupported number is a compliance problem, and that a faithfulness score of 0.9 means one claim in ten has no source. Our judges (P7) give one score per answer from a model. That is useful for trends but cannot say which number is unsupported. The site also sets a cost goal in rupees, and cost must be plain arithmetic, never model output (AGENTS.md).

## Decision

1. **Figure gate (gating, deterministic).** `app/evaluation/figures.py` lists every number in a non-abstaining answer (citations removed) that no context text contains. Values are compared as `Decimal`, so 1.0 and 1.00 match. Any entry fails the verdict as `figures`. An abstention is not checked, because it may name its own limits.
2. **Claim faithfulness (reported, not gating yet).** `app/evaluation/claims.py` asks a judge to split the answer into claims and mark each one. The score is supported ÷ total, and 0.0 when the reply cannot be read. The site's bar of 1.0 is printed by the CLI and is **not** a gate until P10 measures how often the judge's claims are wrong.
3. **Cost (plain Decimal).** `app/evaluation/cost.py` computes INR cost from estimated tokens and two prices read from the environment. A missing price fails fast. `COST_CAP_INR = 1` (`app/config.py`) is the cap from DESIGN section 2.
4. **Token estimates.** `Run` counts characters sent and received and divides by `TOKEN_CHARS` (4). Provider usage replaces this in P10.

## Alternatives

- **Only the judges.** Cheaper to write, but gives one score with no location for the bad figure. Rejected for finance.
- **A claim-level gate now.** Blocks answers on a judge whose error rate is not yet known. Deferred to P10.
- **Hard-coded prices.** Prices change, and a wrong price gives a wrong cap. Rejected.
- **Float arithmetic.** `0.1 + 0.2` is not `0.3`. Decimal avoids the drift on money and ratios.

## Consequences

- The figure gate can fail a correct answer that writes a number differently (for example "two business days" with no "2"). The fix is to write the figure, not to skip the gate.
- A year inside a word (`FY2024`) is not checked. Years written alone are.
- Numbers from the calculator appear in the evidence text, so a computed ratio passes the gate, and its inputs are on record.

## Evidence

- `code/tests/test_figures.py`, `code/tests/test_claims.py`, `code/tests/test_cost.py`, `code/tests/test_finance_math.py`.
- The gate is also exercised in `code/tests/test_citation_gate.py` and `code/tests/test_tool_agent.py`.
