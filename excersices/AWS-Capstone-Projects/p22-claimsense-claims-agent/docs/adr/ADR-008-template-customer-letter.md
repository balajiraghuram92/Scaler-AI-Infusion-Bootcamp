# ADR-008: Customer letter from a template, not an LLM

**Status:** Accepted.

**Context:** The site writes the customer letter with an LLM. The letter states the payable amount and the reasons, and the amount must match the breakdown exactly.

**Decision:** `domain/letter.py` renders the letter from the Decimal breakdown and the reason. The LLM does not write the letter.

**Alternatives rejected:**
- LLM letter: a second place where an amount can be wrong, a cost per claim, and a non-deterministic output that is hard to test offline.

**Consequences:**
- The letter reads more plainly than the site's example. A later LLM rewrite of the wording must keep the amounts from the template, and an eval must check them.
- The letter is not yet attached to the finish node (open item).
