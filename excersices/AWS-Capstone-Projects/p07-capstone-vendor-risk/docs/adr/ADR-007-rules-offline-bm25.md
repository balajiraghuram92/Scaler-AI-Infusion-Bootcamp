# ADR-007: Rules decide, offline BM25 ranks, the fictional corpus is the offline path

Status: accepted, 27 Nov 2026 (fix pass).

**Context.** The site brief says the model never decides a verdict, UNKNOWN beats a guess, and the fictional corpus must give the same answer every run. It also names hybrid search, a reranker, live research and an LLM router.

**Decision.** Verdicts come from `app/site/rules.py` (eight rule types). Evidence comes from page kinds (documented, third party, claimed, rumour), never from a model. `enforce_evidence` turns any PASS or FAIL without a cited fact into UNKNOWN. Policy search is BM25 from the existing policy store, applied after the ACL, status and trust filters. The live paths (hybrid search, reranker, LLM router and LLM-as-judge, live web) are stages; they are not built here.

**Consequences.** The offline scorecard is reproducible. The known failure `pq-who-approves` is expected to fail on keyword search, as the site says; the scorecard reports it separately. Nothing is measured yet: every number is a target until someone runs the tests.

**Alternatives.** An LLM verdict with rules as a check (rejected by the site's rule that the model never decides). Live search in the test path (rejected: no network in tests).
