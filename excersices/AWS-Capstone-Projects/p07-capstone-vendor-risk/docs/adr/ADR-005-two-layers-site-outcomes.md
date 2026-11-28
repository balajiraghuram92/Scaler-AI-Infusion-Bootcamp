# ADR-005: Two layers, and the site's outcome words

Status: accepted, 27 Nov 2026 (fix pass).

**Context.** The site brief asks for the Nimbu Mart data pack, eleven tiered requirements with PASS, FAIL, UNKNOWN, NEEDS_REVIEW and NOT_APPLICABLE, and BLOCKED, CONDITIONAL and READY outcomes. The v1 graph (requester answers, low, medium and high risk) was built from an earlier brief and is sound. The brief said to extend, not rewrite.

**Decision.** Keep the v1 graph unchanged. Add the site layer in `code/app/site/`, a deterministic pipeline with no model in any verdict. Two changes touch shared files: `RiskReview.outcome` (optional, None on the v1 path) and a `gate.decide` refusal for approving a BLOCKED review. The site outcome is the public word. Mapping for readers: BLOCKED is high, CONDITIONAL is medium, READY is low. Unlike v1, a READY review still needs a person: the site says the system never approves.

**Consequences.** Two paths exist. The API serves v1; the site pipeline runs from `app/site/run_assessor.py` and the scorecard. Putting the site pipeline inside the LangGraph graph is a stage, not built. The word "approved" never describes a vendor in report text (`guardrails.check_output`).

**Alternatives.** Rewrite the graph around the site data model (rejected: too large to do without running it). Keep only v1 (rejected: fails the site's acceptance tests).
