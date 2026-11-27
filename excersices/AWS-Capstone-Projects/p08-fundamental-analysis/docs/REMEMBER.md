# What to remember: p08 fundamental analysis

Written 26 Nov 2026. Updated 27 Nov 2026 (fix pass). One page. Fictional data. Not investment advice.

## The design in one line

Python does the numbers, the rules and the rating. The LLM writes the words. LangGraph fans five lenses out in parallel and fans them into one portfolio manager, who issues the rating.

## Framework choice (ADR-001)

- Criteria for this job: a fixed graph with parallel branches and one fan-in, explicit typed state, and LangChain model classes. Popularity did not decide it.
- LangGraph won here on explicit state, fan-in with reducers, LangChain model classes, and cheap offline fakes.
- CrewAI is quick for role-play crews. The OpenAI Agents SDK is strong on OpenAI tracing. AutoGen is conversational, and its successor path is still moving. Re-check release status before you commit.

## Design choices (ADR-002, ADR-003, ADR-004)

- Numbers come from Python. Every number in the output traces to a function and a test.
- Stances, labels and the rating come from fixed rules and one 5 by 4 table. Rewording a prompt cannot flip a view.
- DCF inputs come from rules with reasons, not from the model (ADR-003). The brief prints the reasons.
- The input is a company file in v1. Live market data is a later phase (ADR-004).
- The LLM returns JSON text. It is parsed into Pydantic. A bad reply becomes an error report, not a crash.

## Maths rules

- Ratios and money are `Decimal`, read from JSON strings. A bare JSON number is refused, because `json.loads` would make it a float first.
- Round only at the output, with ROUND_HALF_EVEN: 4 dp for ratios, 2 dp for multiples and money, 1 dp for percentages.
- CAGR needs a positive start and end. When it is undefined, raise and report. Never invent a rate.
- A zero or negative denominator raises. A loss-making firm gets error reports from the growth, valuation and risk lenses, which divide by earnings. The margin lens still shows its real, negative margins. Negative equity errors the ratio, valuation and risk lenses, which divide by equity.
- DCF: the terminal growth never goes above 3%, and the discount rate must be above it.
- Peer premiums are capped at +/-100% before weighting, so one extreme multiple cannot decide the verdict.

## Graph rules

- Fan-out: five edges leave `prepare`, so the lenses run in one step.
- Fan-in: five edges enter the portfolio manager, so it runs once, after all five.
- Concurrent writes need a reducer. `reports` uses `operator.add`. Without it, LangGraph refuses parallel writes to the same key.
- Each lens turns expected failures (bad maths input, missing market, peer or news data, a provider error, a bad JSON reply) into its own error report, so one lens cannot stop the others. An unexpected bug still raises, on purpose.
- A lens with no usable input makes no LLM call.
- The rating is issued only for a complete view. A failed thesis call keeps the rating.

## Testing rules

- Every test is offline. A scripted fake routes each call by the `ROLE:` line in its system prompt.
- Count the calls: each lens once, the portfolio manager once. This catches accidental double runs.
- Golden values are worked by hand. If a golden test fails, check the arithmetic by hand before you change the expected value. The DCF fixture value (30.92) is hand-worked and not yet run.
- Every rating cell and label band has a test, so the site's tables are checked, not just quoted.

## Limits to say out loud

- Fictional data, teaching thresholds (including our growth cap, the recency rule and the risk bands), no retries, no persistence, one company per run.
- Narrative numbers are not yet checked against the metrics (DESIGN §12, item 1).
- The site's Apple sample ($133.92) depends on live data, so we do not reproduce it.
- Not investment advice.

## Lines for an interview

- "I kept the LLM out of the arithmetic and out of the rating. Golden tests and a 20-cell table prove the labels."
- "Failure is data. A lens that cannot compute says so in its own report, and the others still run."
- "I chose LangGraph for explicit state and fan-in. I can also say when CrewAI would be faster."
- "The DCF inputs are rules with reasons, not a model's guess. I can say which of my choices the site did not give, and why."
