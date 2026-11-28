# ADR-003: Rules in Python, not the LLM, set DCF inputs, labels and the rating

- Status: Accepted, 27 Nov 2026 (fix pass)
- Scope: p08 fundamental analysis, valuation, peers, news and the rating.

## Context

The site lets the ValuationAgent choose DCF growth and discount rates inside rules, and lets the financial agent and the report writer assign verdict words. It also passes a hand-off block from one agent to another. Three problems follow. The choice cannot be unit-tested. A reworded prompt can change a valuation. And the site's own bugs show a model classifying numbers inconsistently (4.8, bug 1).

## Decision

1. **DCF inputs by rule.** `app/dcf.py` `choose_inputs` applies the site's baseline (8%, 9%, 3%) and its triggers. Each input carries a reason string, which the brief prints. Where the site is vague, we chose and recorded the choice:
   - FCF CAGR is taken over the fiscal years given (two intervals in the fixture), not literally three years.
   - The growth move is capped between 6% and 12% (our choice, so one strong year cannot drive the value).
   - Shrinking revenue (both latest years negative) sets growth to 3% (our value; the site says only "below 6%").
   - The discount rate moves to 10%, the lower end of the site's range, when debt/equity is above 3.0 and FCF fell. The site uses the operating cash-flow trend, which v1 does not carry.
2. **Labels and rating by table.** `app/verdicts.py` holds the five-level scales, the combine rule and the 5 by 4 rating table. The rating is issued only for a complete view.
3. **Peer premiums capped.** Each premium is capped at +/-100% before weighting (`app/peers.py`). The site allows a cap or the median and did not choose; we chose the cap (see DESIGN §12 item 8).
4. **One superstep.** Valuation does not wait for the financial lens, because the DCF reads the payload. The site's three phases become one fan-out. The valuation lens still gets the same numbers.
5. **Sentiment confidence rule.** Our rule: LOW under 5 articles; HIGH with 10 or more articles, 7 or more within 30 days of the newest article; MEDIUM otherwise. The site gives the rule only in words.

## Alternatives considered

| Option | Why not |
|---|---|
| The LLM picks DCF inputs inside the rules (site) | The choice is untestable, and rewording the prompt can change the value. |
| The LLM assigns labels from the numbers (site bug 1) | The same numbers gave different labels across runs on the site. |
| A hand-off block from one agent to the valuation agent (site) | It adds a dependency, and the DCF needs only the payload. |
| Median instead of the cap for peers | Undecided. Kept as an open question. |

## Consequences

- Every label, rating and DCF input is reproducible by a test. The LLM writes words about them and nothing else.
- The rules are teaching values. DESIGN §12 item 9 lists them, and each needs a sensitivity check before a learner relies on it.
- The valuation lens and the financial lens no longer depend on each other, which costs nothing in latency.

## Revisit when

- A live run shows the labels moving with small input changes. That means the thresholds need a sensitivity study.
- A sector-specific model is needed (banks and insurers). Then the rules become a table per sector, with its own ADR.
