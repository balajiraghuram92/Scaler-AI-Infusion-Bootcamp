# Session handoff: EPAM interview sprint (updated 10 Dec 2026)

Open this first on any machine. Fuller history: [EPAM_INTERVIEW_PREP.md](EPAM_INTERVIEW_PREP.md) (§3 settled facts, §5 plan, Session log).

## Paste this into a new Claude session to continue
```
Read SESSION_HANDOFF.md, then excersices/Lab-project/Practice/docs/interview-sprint/INTERVIEW_SIMULATION.md, BACKPORT_FINAL.md and LOCALIZER_FINAL.md. Both project stories are final. Start Python + AI-engineering concept prep tied to the two projects, then run interview simulations following INTERVIEW_SIMULATION.md (one question at a time, blunt critique, model answer framed on the real system).
```

## Latest (10 Dec 2026)
- **Both project stories are final:** [BACKPORT_FINAL.md](excersices/Lab-project/Practice/docs/interview-sprint/BACKPORT_FINAL.md) (scope: backporting only) and [LOCALIZER_FINAL.md](excersices/Lab-project/Practice/docs/interview-sprint/LOCALIZER_FINAL.md). Mock rules: [INTERVIEW_SIMULATION.md](excersices/Lab-project/Practice/docs/interview-sprint/INTERVIEW_SIMULATION.md).
- **Next:** Python + AI-engineering concepts (tied to the projects), then mocks. Saturday morning: light review only.
- **Not committed on purpose:** Gemini's G1/G2 changes to `api/bots/issue_intel/ast_map.py`, `backport.py` and their two tests are still unreviewed in the working tree.
- Private archive: `excersices/Lab-project/Practice/docs/interview-sprint/_private_reference/` is git-ignored, so it exists only on the Mac where it was copied.

## Where we stopped
- **Interview:** Sat 12 Dec 2026, face to face in Hyderabad, Senior/Lead AI Engineer.
- **Current activity:** walking the learner through the **non-AI Python code** so they can explain each script and why each library was used.
  - **issue_intel** (`excersices/Lab-project/Practice/api/bots/issue_intel/`):
    1. `repo_fixture.py` + `gitops.py` ✓
    2. `branch_select.py` + `schemas.py` ✓
    3. `ast_map.py` ✓
    4. `backport.py` ✓ (limits found: import/NameError failures count as "reproduced"; test-file imports dropped)
    5. `state.py` + `graph.py` + `mcp_servers/` ✓
    6. **AI code: CA1 `adapter.py` ← next**, then CA3 `agents.py` + `supervisor_graph.py`, CA4 `rag/`, CA5 `eval/`, CA6 `router.py`
  - Localizer foundation cards are already on `concept-cards.html`; walk them after issue_intel. JD coverage plan: [CONCEPT_COVERAGE.md](excersices/Lab-project/Practice/docs/interview-sprint/CONCEPT_COVERAGE.md)
  - Queued build (Gemini): multi-language `LanguageAdapter` (tree-sitter C++/Java), class-qualified keys, tie → needs_human, override scan.
  - **localizer** (`.../api/bots/localizer/`), after issue_intel:
    1. `hashing` + `models` + `syntax` + `masking`
    2. `translator_client` + `validators` + `scoring`
    3. `batching` + `pipeline`
    4. `calibration` + `exporters` + fixtures
  - Then **recall questions** on what the learner understood.
  - Then a walkthrough of the **AI code** agy built (CA1–CA6, below).
- **Gemini build prompts G1–G7** (fixes + JD gaps; paste one at a time, Claude reviews each): [GEMINI_FINISH_PROMPTS.md](excersices/Lab-project/Practice/docs/interview-sprint/GEMINI_FINISH_PROMPTS.md)
- **Friday interview session:** use [BACKPORT_STORY_PREP.md](excersices/Lab-project/Practice/docs/interview-sprint/BACKPORT_STORY_PREP.md) (real workflow vs prototype, concepts, limits, cross-questions to answer).
- Reference sheet for every script: [FOUNDATIONS_WALKTHROUGH.md](excersices/Lab-project/Practice/docs/interview-sprint/FOUNDATIONS_WALKTHROUGH.md).

## What exists (all pushed to origin/main)
| What | Commit(s) | Status |
|---|---|---|
| Foundations: issue_intel + localizer (non-AI, 86 tests) | `8fcce51` | Built by Claude + Haiku, reviewed |
| Walkthrough doc, SA7 prompt | `5d314f7` | Done |
| agy prompts for remaining work, CA1–CA6 | `772f3eb` ([CHAT_A_REMAINING_PROMPTS.md](excersices/Lab-project/Practice/docs/interview-sprint/CHAT_A_REMAINING_PROMPTS.md)) | Done |
| Super app SA1–SA7 (doc-rag, investment-committee, assistant supervisor, agentic-rag, eval gate, UI, claimsense) | `6ea8028` | Built by Gemini, **unreviewed** |
| CA1 LLM hunk adapter · CA2 localizer judge + calibration + review interrupt · CA3 multi-agent supervisor · CA4 RAG with scopes + approval token · CA5 eval scorecard · CA6 routers + Postgres repo | `8843002`..`47826f6` | Built by agy, tagged `[AI, unreviewed]` |

**Last verified:** `cd excersices/Lab-project/Practice/api && python -m pytest -q -p no:cacheprovider tests` gave **407 passed, 3 skipped** (the skips need `TEST_DATABASE_URL`).

## Still to do before Saturday
1. Finish the code walkthrough above, then the recall questions.
2. Review the agy commits (`git show <sha>`) and do the PATCH-POINTs (grep `PATCH-POINT` in `api/bots/issue_intel`, `api/bots/localizer`).
3. II5 story debate (Claude): settle the final 2-minute and 10-minute versions of the Issue Intelligence story.
4. Prep blocks: answers to the 4 screening questions → 2-min intro; coding drills (learner writes on paper, posts photos); LangGraph Parsons puzzles; classical ML; CI/CD/MLOps + AWS (Bedrock/ECS/EKS/ECR/API Gateway); mocks.
5. Open learner questions: fine-tuning hands-on? Which project is "data-focused"? Two stakeholder stories (a disagreement; a scope/priority trade-off).

## Rules that matter
- Resume numbers are final: **2–3 weeks saved per case on an ~8-week cycle**. No client names. Synthetic names in prototypes (Acme Engine, ACME-123).
- Never read or commit `.env`. Never `git add -A` while another agent shares the checkout.

## New machine setup
```bash
git pull
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r excersices/Lab-project/Practice/requirements.txt
cd excersices/Lab-project/Practice/api && python -m pytest -q -p no:cacheprovider tests
```
