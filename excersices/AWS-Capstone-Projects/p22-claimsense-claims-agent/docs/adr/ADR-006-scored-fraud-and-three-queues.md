# ADR-006: Scored fraud signals with three queues (AUTO, ADJUSTER, SIU)

**Status:** Accepted. The scoring and the queue rule are reference code with offline tests. The graph still uses the earlier two-state decision (open item, DESIGN.md section 12).

**Context:** The site asks for a fraud score with explained points, an adjuster queue for scores 25 to 49 and an SIU queue for 50 and above, and an auto-approve only when the claim is clean. The earlier `domain/fraud.py` returns flags, not a score.

**Decision:** `domain/motor_fraud.py` keeps the site's points per signal and sums the fired signals. The LLM contributes only the severity of a document contradiction (high 25, medium 10, low 0). `domain/motor_route.py` maps the score and the other facts to AUTO_APPROVE, ADJUSTER_REVIEW or SIU_INVESTIGATION. Any recommended rejection, total loss or payable above 50,000 goes to the adjuster.

**Alternatives rejected:**
- A trained classifier: no labelled fraud history yet. The points stay explainable, and a model can later use the same signals.
- Letting the LLM give the score: the score sets a queue, so it is code, not model output.

**Consequences:**
- Two fraud paths exist in the code until the graph is rewired: the flags in `fraud.py` and the score in `motor_fraud.py`. Remove one when the graph uses the score.
