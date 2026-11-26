# What to remember: p08 fundamental analysis

Written 26 Nov 2026. One page. Fictional data. Not investment advice.

## The design in one line

Python does the numbers and the rules. The LLM writes the words. LangGraph fans four analysts out in parallel and fans them back into one portfolio manager.

## Framework choice (ADR-001)

- Criteria for this job: a fixed graph with parallel branches and one fan-in, explicit typed state, and LangChain model classes. Popularity did not decide it.
- LangGraph won here on explicit state, fan-in with reducers, LangChain model classes, and cheap offline fakes.
- CrewAI is quick for role-play crews. The OpenAI Agents SDK is strong on OpenAI tracing. AutoGen is conversational, and its successor path is still moving. Re-check release status before you commit.

## Design choices (ADR-002)

- Numbers come from Python. Every number in the output traces to a function and a test.
- Stances and verdicts come from fixed rules. Rewording a prompt cannot flip a view.
- The LLM returns JSON text. It is parsed into Pydantic. A bad reply becomes an error report, not a crash.

## Maths rules

- Ratios and money are `Decimal`, read from JSON strings. A bare JSON number is refused, because `json.loads` would make it a float first.
- Round only at the output, with ROUND_HALF_EVEN: 4 dp for ratios, 2 dp for multiples and money.
- CAGR needs a positive start and end. When it is undefined, raise and report. Never invent a rate.
- A zero or negative denominator raises. A loss-making firm gets error reports from the growth, valuation and risk lenses, which divide by earnings. The margin lens still shows its real, negative margins. Negative equity errors the ratio, valuation and risk lenses, which divide by equity.

## Graph rules

- Fan-out: four edges leave `prepare`, so the analysts run in one step.
- Fan-in: four edges enter the portfolio manager, so it runs once, after all four.
- Concurrent writes need a reducer. `reports` uses `operator.add`. Without it, LangGraph refuses parallel writes to the same key.
- Each analyst turns expected failures (bad maths input, missing market data, a provider error, a bad JSON reply) into its own error report, so one lens cannot stop the others. An unexpected bug still raises, on purpose.
- A lens with no usable input makes no LLM call.

## Testing rules

- Every test is offline. A scripted fake routes each call by the `ROLE:` line in its system prompt.
- Count the calls: each analyst once, the portfolio manager once. This catches accidental double runs.
- Golden values are worked by hand. If a golden test fails, check the arithmetic by hand before you change the expected value.

## Limits to say out loud

- Fictional data, teaching thresholds, no retries, no persistence, one company per run.
- Narrative numbers are not yet checked against the metrics (DESIGN §12, item 1).
- Not investment advice.

## Lines for an interview

- "I kept the LLM out of the arithmetic, and golden tests prove the numbers."
- "Failure is data. A lens that cannot compute says so in its own report, and the others still run."
- "I chose LangGraph for explicit state and fan-in. I can also say when CrewAI would be faster."
