# ADR-002: Figure guard in code, not an LLM judge

- **Status:** Accepted, 26 Nov 2026. Not yet run.
- **Context:** A memo that states a figure no source supports is worse than a shorter memo. An LLM judge could check each sentence. It costs money, adds latency, and can be wrong in ways we cannot test offline.
- **Options:**
  - (a) No check.
  - (b) An LLM judge over each sentence.
  - (c) Code: extract figures with a regex, normalise them with `Decimal`, check each against the sentence's cited sources, and count distinct domains.
- **Decision:** (c). A sentence is withheld, as a whole, if any figure in it is absent from all admitted sources (`not_in_sources`) or is cited from fewer than two domains (`needs_two_domains`). Withheld sentences are counted in the memo, not quoted, so the memo itself carries no unsupported figure.
- **Consequences:**
  - Deterministic and offline.
  - False negatives on the safe side: figures written in words are not checked at all; the same figure in two units is withheld.
  - Strict: derived figures (growth %, differences) are withheld because no source states them. Recall will be low until section 12 item 3 is decided.
  - Domain counting uses the last two host labels. Syndicated copies of one story count as two domains. Public suffixes such as `.co.uk` merge different publishers into one domain, which is over-strict.
  - Only the model's sentences are checked. The header and budget lines come from run data.
- **Tests:** `tests/test_numbers.py` and the figure assertions in `tests/test_end_to_end.py`.
- **Revisit when:** a labelled set of 20 live questions shows the guard withholding more than half of the sentences a human marks correct, or a judge model beats it on the same set.
