# Session handoff (updated 14 Dec 2026)

**Current work: the 2027 learning plan.** Open [LEARNING_TRACKER.md](LEARNING_TRACKER.md) first (paste-ready prompt + "Resume here"), then [LEARNING_PLAN_2027.md](LEARNING_PLAN_2027.md). Rules: `AGENTS.md` → "Start here", item 0 (I write all code; agents explain, review and hint).

## Paste this into a new Claude / Gemini / Codex session to continue
```
Read LEARNING_TRACKER.md, then LEARNING_PLAN_2027.md and AGENTS.md ("Start here", item 0). I'm on the 2027 learning plan: I write all the code and tests myself; you explain, ask questions, review and give hints only. Continue from "Resume here" in LEARNING_TRACKER.md and update it at the end of the session.
```

---

# Archived: EPAM interview sprint (finished 12 Dec 2026, not selected)
Everything below is history. Fuller record: [EPAM_INTERVIEW_PREP.md](EPAM_INTERVIEW_PREP.md).

## Latest (11 Dec 2026)
- **Mock interview is fully scripted:** [MOCK_PLAN.md](excersices/Lab-project/Practice/docs/interview-sprint/MOCK_PLAN.md) (question sequence across Round 1 / Round 2 / Round 3 / HR, follow-ups, what an Advanced answer must include, source § for each model answer, drill queue) and [MOCK_TRACKER.md](excersices/Lab-project/Practice/docs/interview-sprint/MOCK_TRACKER.md) (live status, scores, weak spots). **Next action: R1-01.**
- **EPAM research folded in:** first-hand Senior AI reports (LeetCode, Glassdoor x5, InterviewQuery x2) and the Scaler question bank, summarised in [INTERVIEW_SIMULATION.md](excersices/Lab-project/Practice/docs/interview-sprint/INTERVIEW_SIMULATION.md). Learner rule: stay inside our circle.
- **Resume re-aligned with the finals (11 Dec):** bug-fix claims, $/% numbers, "hackathon", "1-2 engineer team" and the personal projects (super app) removed. The file lives only on the Mac (contact details, never commit): `~/Downloads/Raghuram_B_Resume_EPAM.pdf`, source `~/Downloads/resume-build/resume.html` (print to PDF with headless Edge or Chrome).
- Both project stories are final: [BACKPORT_FINAL.md](excersices/Lab-project/Practice/docs/interview-sprint/BACKPORT_FINAL.md), [LOCALIZER_FINAL.md](excersices/Lab-project/Practice/docs/interview-sprint/LOCALIZER_FINAL.md).
- Private archive `excersices/Lab-project/Practice/docs/interview-sprint/_private_reference/` is git-ignored (Mac only).
- The code walkthrough below is **paused**: the mock takes priority until the interview.

## Where the code walkthrough stopped (paused until after 12 Dec)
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
- Resume numbers are final: **2–3 weeks saved per case in a ~2-month cycle; 1–5k ports a day**. GenAI: pilot mid-2023 → full implementation late 2023 → production since late 2024. No client names. Synthetic names in prototypes (Acme Engine, ACME-123).
- Never read or commit `.env`. Never `git add -A` while another agent shares the checkout.

## New machine setup
```bash
git pull
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r excersices/Lab-project/Practice/requirements.txt
cd excersices/Lab-project/Practice/api && python -m pytest -q -p no:cacheprovider tests
```
