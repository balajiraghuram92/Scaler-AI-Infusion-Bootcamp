# ADR-008: One provider for every seat, and the committee keeps its rubric thresholds

- **Status:** Accepted for the code as written. Not yet run.
- **Date:** 27 Nov 2026
- **Code:** `app/committee/risk.py`, `app/claims/fraud_debate.py` (single `llm`), `app/core/llminfo.py`

## Context

The site's adversarial debate puts the bull and the bear on different model families, so that same-model blind spots do not hide a weak case (section 8.4). The site's committee risk limits are a 3% single-name cap, a 60% volatility ceiling, and a minimum confidence of 50. Our committee's rubric uses a 5% cap, a 45% volatility ceiling, and a 10 crore daily-value floor, and its fixture gold labels depend on those values.

## Decision

1. Every LLM seat uses the provider from `get_llm()` (Azure AI Foundry through `ChatAnthropic`, AGENTS.md). Bull and bear are not split across families. The fraud advocates also share one model.
2. The committee keeps its rubric thresholds. Changing them would change the 20 gold labels, which the learner's rubric defines (`committee_cases.json`).
3. The site's 3%, 60% and 50 values are noted here. The confidence 50 floor is in code (28 Nov build pass): a chair recommendation below 50 becomes PASS and is marked for review. If the learner wants the site's profile, it is a second `RiskLimits` object, not an edit of the first.

## Alternatives considered

- **A second family through Azure OpenAI.** It is possible, but it adds a provider to AGENTS.md's stack and a new key. That is a learner decision, not a coding one.
- **Replace the rubric with the site's numbers.** Breaks the labelled cases and the committee test that asserts them.

## Consequences

- The debate's judge and devil's advocate are open (DESIGN section 0). When added, they use the same model, so the result is weaker evidence than the site's design. Section 8.4 of the site says the same.
- Swapping models is still one edit in `get_llm()`; the seats only pass `llm`.
