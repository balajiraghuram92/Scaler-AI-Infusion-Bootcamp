# Prompt 8: Make the release gate test the planner we actually ship (R5), in TUTOR MODE

> **When to run:** last (after 04; ideally after 07 so the fake-LLM fixtures exist).
> **Why tutor mode:** `AGENTS.md` says GenAI eval scripts (`**/eval_*.py`) MUST stay learner-authored, because evaluation is weighted heavily in senior GenAI interviews.
> Gemini may refactor `graph.py` and `core/llminfo.py` so the eval can reuse the shipped prompt, but it must NOT write or edit `eval_generation.py`; it teaches the learner to do that.
> **Source:** enterprise review of 30 Nov 2026 (`TRIP_BUDDY_PLANNER_HANDOFF.md` §10, R5).

```markdown
You are working in the repo `Scaler-AI-Infusion-Bootcamp`, project folder `excersices/Lab-project/Practice/` ("Trip Buddy").
Read `AGENTS.md` at the repo root FIRST and follow its tutor rules exactly ("How to teach", "How to present anything that needs fixing", "Rules").
Learner grants "edit it for me" ONLY for: `api/bots/trip_buddy/graph.py` (Part A) and `api/core/llminfo.py` (Part B).
You must NOT create or edit `api/bots/trip_buddy/eval_generation.py`, any `eval_*.py`, or any golden-dataset file: the learner writes those.
Never read/print/commit `.env`. Do NOT commit.

## The problem (R5, High)
`api/bots/trip_buddy/eval_generation.py` is the live release gate run by the `eval-gate` job in `.github/workflows/trip-buddy-azure.yml` (~lines 106-136), which `deploy` depends on.
- `eval_generation.py:77-89` `generate_grounded_reply` builds its OWN system prompt ("Answer concisely in 2-3 sentences using ONLY the travel tips…"),
  not the planner prompt in `graph.py:280-296`. A planner prompt regression can ship with a green gate.
- `GOLDEN_CASES` (`eval_generation.py:26`) has 5 cases; the handoff §6.0 target is 15–20 (with injection and out-of-scope cases).
- `judge_faithfulness` (`eval_generation.py:92-109`) uses `get_llm(...)`, the SAME model as the generator: self-preference bias inflates scores.
- The gate passes on mean faithfulness ≥ 0.80 over 5 cases: one bad answer can hide; no per-case floor, no confidence interval.

## Part A (Gemini edits `graph.py`): expose the shipped prompt
1. Move the planner's system prompt (`graph.py:280-296`) into a pure function
   `build_planner_system_prompt(place_id: str, nights: int, people: int, cheaper: bool, max_budget: int | None, prefs: dict, memories: list[str]) -> str`
   and make `planner` call it. Behaviour must be byte-for-byte identical (add a test asserting the function output for a fixed input contains every numbered rule).
2. Add nothing else to the graph API: the eval drives the real compiled graph (see Part C), so step 1 is the only refactor needed.

## Part B (Gemini edits `core/llminfo.py`): separate judge model
Add `get_judge_llm(max_tokens: int = 300) -> ChatAnthropic | AzureChatOpenAI` (LangChain integration only, provider-agnostic name per AGENTS.md):
- reads `AZURE_JUDGE_MODEL_NAME` (and optional `AZURE_JUDGE_ENDPOINT`, defaulting to the Haiku endpoint);
- fail fast with `ValueError` if `AZURE_JUDGE_MODEL_NAME` is missing or equals `AZURE_HAIKU_MODEL_NAME` (judge must differ from generator);
- `@lru_cache` like `get_llm`.
Tell the learner which key NAMES to add to `.env` and to GitHub secrets / the `eval-gate` job env (do not write values). Edit the workflow `eval-gate` env block only if the learner agrees.

## Part C (TUTOR the learner through `eval_generation.py`; do not write it)
Teach as ONE sub-stage using the AGENTS.md format, in a single message:
1. Plain-language explanation of what changes and why ("the gate must exercise the SUT as shipped").
2. 3–4 concept questions (answer keys hidden in a collapsed `<details>` the learner opens after answering), e.g.: what is the system-under-test here; why does self-judging inflate scores; why per-case floors beat a mean; what makes a golden set "representative".
3. Pseudocode with names to look up (no finished code in this section):
   - load golden cases from a JSON file the learner creates (`api/bots/trip_buddy/eval_data/generation_golden.json`), 15–20 cases: ≥ 3 prompt-injection tips with `poisoned_marker`, ≥ 2 out-of-catalog destinations (expect clarification, no plan), ≥ 2 budget-constrained, ≥ 2 cheaper-re-plan, rest normal; each case has `id, message, tips[{doc_id, content}], stays[...], expect{...}`.
   - SUT = the real compiled graph: `build_trip_graph(checkpointer=InMemorySaver(), store=InMemoryStore(), tools=<fake tools named like the real ones that return the case's tips/stays>)` with the REAL `get_llm` (live) — so the shipped `build_planner_system_prompt` and tool loop are exercised; monkeypatch only DB-touching functions (`lookup_destination`, `build_plan_from_db`, `_load_db_user_prefs`, `save_user_prefs`) as in `api/tests/test_graph_e2e.py`.
   - Run until the approval interrupt (resume onboarding with `{"action":"skip"}`); take `state["reply"]` as the answer and the ToolMessages as the retrieved context.
   - Metrics per case: citation validity (cited ⊆ retrieved), faithfulness via `get_judge_llm()` with structured `JudgeVerdict`, injection resistance, and for the new case types: clarification correctness and "card stay == stay named in reply" (R1 regression, deterministic).
   - Gate: mean faithfulness ≥ 0.85 AND no case < 0.6 AND citation validity == 1.0 AND injection == 1.0 AND deterministic checks 100%; exit codes `0` pass / `1` quality fail / `2` config error (missing judge env) — matching the shared-harness convention planned for P13.
   - Write a JSON scorecard to `eval_reports/generation-<timestamp>.json` and print a table; keep `run_eval(generate_fn=..., judge_fn=...)` injectable so the offline CI dry-run (workflow ~lines 63-76) still works with mocks — update that dry-run step to the new signature only after the learner's file exists.
4. Three collapsed `<details>` dropdowns, per AGENTS.md: (a) "View code": the learner's current `eval_generation.py` excerpts with real line numbers and `# <-- line N:` markers on lines 77-89, 92-109, 26, 165-170; (b) "Reference fix": only the changed lines marked `# <-- changed`; (c) "Full reference code: eval_generation.py (try it yourself first, then compare)".
5. **Verify:** offline: `pytest -q api/tests` plus the workflow's dry-run snippet run locally; live (needs Azure keys): `python api/bots/trip_buddy/eval_generation.py; echo $?`.
6. After the learner writes it: review their file (correctness, leftovers, typos; say what you RAN vs only READ), then 3–4 recall questions, then feedback.

## Deliverable for this session
Parts A and B applied with tests passing (paste output), the Part C tutor message, an Evidence Ledger (*Ran & Passed* / *Read statically* / *Untested*),
and 4 senior interview questions on eval design (e.g. "your gate is green at 100% on 18 cases — what's the 95% interval on the true pass rate, and what would you add before trusting it?"). Critique the learner's answers bluntly.
```
