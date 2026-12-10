# Gemini prompts: finish issue_intel + localizer before Fri 11 Dec

Paste **one prompt at a time** into Gemini (agy), in order. After each one, come back to Claude Code with "review G<n>", and Claude reviews the diff before you start the next.

Why these prompts exist: [CONCEPT_COVERAGE.md](CONCEPT_COVERAGE.md) (JD gaps) and [BACKPORT_STORY_PREP.md](BACKPORT_STORY_PREP.md) §4 (prototype limits found in the walkthrough).

## Rules for every prompt (Gemini must follow; also in AGENTS.md)
- Work only in `excersices/Lab-project/Practice/`. Imports are `bots.<slug>.*`, with no `sys.path` hacks.
- **Touch only the files each prompt names.** Never `git add -A` (other agents share this checkout). **Do not commit**: leave the diff for review.
- Offline tests only: fake LLMs and fake embeddings. **No SQLite, Chroma or FAISS** (PostgreSQL + pgvector only; in-memory fakes in tests).
- LLM calls go through LangChain via `core/llminfo.py` and fail fast on missing config. Never read or print `.env`.
- Keep every existing `PATCH-POINT` comment and add the new ones named below.
- Finish with: `cd excersices/Lab-project/Practice/api && python -m pytest -q -p no:cacheprovider tests`. Paste the summary line and list the changed files.

---

## G1: backport.py honesty fixes (non-AI, ~30 min)
```
Read AGENTS.md, then excersices/Lab-project/Practice/api/bots/issue_intel/backport.py and api/tests/issue_intel/test_backport_and_graph.py.
Fix two bugs found in review. Touch only backport.py, gitops.py (if needed) and api/tests/issue_intel/test_backport_and_graph.py.
1) "Fails for the wrong reason counts as reproduced" (_backport_one, the line `if _run_regression(...).passed:`): a ported test that fails with ImportError / NameError / collection error is treated as "bug reproduced". Add a check: the pre-fix run must fail with an assertion failure (AssertionError in pytest output, return code 1, not 2/4/5). Otherwise return needs_human with reason "regression failed for the wrong reason: <last line>". Add a helper `failed_on_assertion(run: TestRun) -> bool`.
2) "Test-file imports are dropped" (added_test_source + port_regression_test): keep the module-level imports of the fix's test file (other than the import of the fixed function, which is rewritten) so tests using pytest.approx or helpers still run. Return them separately and prepend them in port_regression_test.
Add tests: (a) a ported test that raises NameError → needs_human "wrong reason"; (b) a fix test that uses `import pytest` + pytest.approx ports and runs correctly on release/2021.3.
Add `# PATCH-POINT G1-a: what counts as a valid reproduction` above failed_on_assertion. Run the full suite. Do not commit.
```

## G2: ast_map qualified keys + tie detection (non-AI, ~30 min)
```
Read AGENTS.md, then api/bots/issue_intel/ast_map.py and api/tests/issue_intel/test_ast_and_branches.py.
Fix: functions are matched by bare name and the first match wins, so two classes with a method `total` are ambiguous.
Touch only ast_map.py and test_ast_and_branches.py.
1) list_functions / _functions: track the enclosing class, so the key is `ClassName.method` for methods and `name` for top-level functions. Keep FunctionInfo backward compatible (add a `qualname: str` field).
2) find_counterpart: accept a qualified name. An exact qualname match wins (score 1.0). If only the bare name matches and more than one candidate has it, do NOT pick one: fall through to structural scoring.
3) Structural step: use shape_hash as a fast path (equal hash = score 1.0). If the top two scores are within TIE_EPSILON = 0.02 (new `# PATCH-POINT G2-a: tie epsilon`), return None with no match (the caller already maps None to needs_human), and expose `last_ambiguity: list[Match]` or return a small `MatchResult(match, ambiguous_candidates)`. Choose the least invasive option and keep backport.py working.
Tests: two classes with an identical `total` method → ambiguous → None; class-qualified exact match wins; the shape_hash fast path gives 1.0. Run the full suite. Do not commit.
```

## G3: MCP scopes from auth, not from the LLM (security, ~30 min)
```
Read AGENTS.md (Architecture invariants: user identity/permissions come only from the authenticated request, never from LLM-chosen arguments), then api/bots/issue_intel/mcp_servers/jira_server.py, slack_server.py, api/bots/issue_intel/agents.py and api/tests/issue_intel/test_mcp_servers.py.
Bug: `search_corpus(query, allowed_scopes)` and `get_commit(sha, allowed_scopes)` take scopes as a tool argument the model fills in, so a prompt-injected ticket can request ["restricted"].
Fix (touch only the files above):
1) Remove allowed_scopes from the MCP tool signatures. Resolve scopes server-side from a caller context: an env/config mapping `ISSUE_INTEL_CALLER_SCOPES`, or a `resolve_scopes(caller_token)` function that reads a token passed at server start (stdio has no per-request headers; document this). Default = ["public"].
2) Make both tools use the same default (today get_commit defaults to public+internal and search_corpus to public).
3) Keep plain-function versions that take scopes for in-process use by agents.py (the agent passes scopes from the authenticated request/RunnableConfig, not from the LLM).
4) Start intel_mcp too: add `--server jira|intel` to __main__.
Tests: the tool schema has no allowed_scopes parameter; restricted records are never returned via the MCP tool; the in-process path with explicit scopes still works.
Add `# PATCH-POINT G3-a: scope resolution`. Run the full suite. Do not commit.
```

## G4: approval decision validation in the backport graph (~20 min)
```
Read AGENTS.md, then api/bots/issue_intel/graph.py, api/bots/issue_intel/rag/writeback.py (approval tokens) and api/tests/issue_intel/test_backport_and_graph.py.
Bug: graph.py `approval` node accepts any resumed value as the decision.
Fix (touch only graph.py + that test file): after `decision = interrupt(...)`, validate it with a Pydantic model `ApprovalDecision(approved: bool, approver: str, branches: list[str] = all, comment: str = "")`. Reject an empty approver or unknown branches by raising ValueError (the run stays paused and can be resumed again). Keep zero side effects above interrupt(). Store the validated decision as JSON.
Tests: a valid resume is stored; a resume with no approver raises; unknown branch names raise. Run the full suite. Do not commit.
```

## G5: issue_intel eval gate in CI (CI/CD gap, ~20 min)
```
Read AGENTS.md, .github/workflows/eval-gate.yml and api/bots/issue_intel/eval/run_eval.py.
Add a second job `issue-intel-eval` to .github/workflows/eval-gate.yml (do not change the existing job):
- same checkout / setup-python 3.12 / pip cache / requirements install;
- `git config --global user.email ci@example.com && git config --global user.name ci` (seeded bugs create temp git repos);
- run `pytest -q api/tests/issue_intel` from excersices/Lab-project/Practice;
- run `PYTHONPATH=api python -m bots.issue_intel.eval.run_eval` and let its exit code gate the job (0 ship, 1 below threshold, 2 leakage, 3 error; confirm these meanings from run_eval.py and write them in the step name);
- upload the printed scorecard as an artifact (tee to scorecard.txt, then actions/upload-artifact@v4 with if: always()).
Touch only eval-gate.yml. Validate the YAML locally (python -c "import yaml,sys; yaml.safe_load(open(...))"). Do not commit.
```

## G6: classical-ML triage baseline (classical ML gap, ~60 min)
```
Read AGENTS.md, then api/bots/issue_intel/agents.py (TriageAgent / TriageResult), api/bots/issue_intel/fixtures/jira.json and api/bots/issue_intel/fixtures/corpus/.
Goal: a classical-ML baseline next to the LLM triage agent, so we can say "LLM vs TF-IDF + logistic regression, measured".
Create (new files only, plus one line in requirements.txt):
1) api/bots/issue_intel/fixtures/triage_labels.json: 120 synthetic ticket texts (summary + short description; Acme Engine, no real names) labelled with one component from [api, auth, billing, docs, reports, ui], roughly balanced, with some deliberately ambiguous ones.
2) api/bots/issue_intel/ml_triage.py: scikit-learn Pipeline(TfidfVectorizer(ngram_range=(1,2), sublinear_tf=True), LogisticRegression(max_iter=1000, class_weight="balanced")); a stratified train/test split with a fixed random_state; train(), predict_component(text) -> (label, probability); evaluate() -> precision/recall/F1 per class, macro-F1, confusion matrix (sklearn.metrics); a 5-fold cross-validation score. Low-confidence rule: probability < THRESHOLD (# PATCH-POINT G6-a) -> "needs_llm" (route to the LLM triage agent). That's the cascade: cheap model first, LLM only when unsure.
3) api/tests/issue_intel/test_ml_triage.py: deterministic; macro-F1 above a sane floor on the fixture; low-confidence routing works; the confusion matrix shape is 6x6.
4) Add scikit-learn to excersices/Lab-project/Practice/requirements.txt (pin a version).
Print a short report at the end of the run: macro-F1, per-class F1, and % routed to the LLM. Run the full suite. Do not commit.
```

## G7: localizer small fixes (~30 min)
```
Read AGENTS.md, then api/bots/localizer/validators.py, exporters.py, translator_client.py and their tests in api/tests/localizer/.
Touch only those files.
1) V008 false positives: legitimate identical strings ("OK", brand names, "km/h") are flagged untranslated and capped at 2. Add an allow-list: Glossary.do_not_translate terms + a per-locale `identical_ok` set in fixtures/glossary.json (add the key; keep the loader backward compatible). Skip V008 when the visible source is fully covered by allowed terms.
2) CSV formula injection: also guard cells starting with "\t" and "\r" (OWASP).
3) AzureTranslatorClient.translate_html: retry with exponential backoff and jitter on 429 / 5xx (max 3 tries, honour Retry-After). Keep build_request testable; inject a sleep function for tests.
Tests for all three, using httpx.MockTransport for the retry. Run the full suite. Do not commit.
```

## G9: supervisor safety fixes (CA3 review, ~45 min)
```
Read AGENTS.md (Architecture invariants), then api/bots/issue_intel/supervisor_graph.py, agents.py and api/tests/issue_intel/test_supervisor_agents.py.
Fix the review findings. Touch only those three files.
1) Approval fails OPEN: `decision.get("approved", True)` (sync and async review nodes) treats a resume of {} as approved. Validate the resume with a Pydantic `ReviewDecision(approved: bool, approver: str)` (no default for approved). A missing or invalid decision raises ValueError, so the run stays paused.
2) The LLM picks the target branches: `versions = state.get("affected_versions") or result.affected_versions`. Never use LLM output for this. Take affected_versions from the Jira issue (mcp get_issue -> affected_versions) or the caller's state; if neither exists, end as needs_human with reason "no affected versions from ticket".
3) The scope default when config has none is {"public","internal"}: fail closed to {"public"} (triage node, both variants, and the TriageAgent default).
4) Decorative LLM supervisor: either remove supervisor_llm, or keep it but (a) record its tokens and cost in a "supervisor" StageRecord and (b) document in a comment that it can only confirm the expected transition. Prefer removal; keep the parameter as deprecated (ignored) so callers don't break.
5) Remove the sync/async duplication: put the shared node logic in plain helper functions that both builders call (async wraps them with asyncio.to_thread).
6) (CA6 router, api/bots/issue_intel/router.py + core/streaming.py + core/users.py) _translate_resume: unknown action -> raise HTTPException(422), never pass the raw dict through. Derive allowed_scopes from the authenticated user's role in get_current_user and put them in config["configurable"] in stream_graph (default ["public"]). Build the issue-intel graph in the FastAPI lifespan (not lazily per request), and refuse to start without a checkpointer outside tests. Tests: {"action":"maybe"} -> 422; config contains allowed_scopes.
Tests: resume with {} raises; approved=false gives outcome "rejected"; the LLM triage's affected_versions are ignored when the ticket has its own; no-config scopes == {"public"}. Keep # PATCH-POINT CA3-a/b/c. Run the full suite. Do not commit.
```

## G10: adapter + fix-agent robustness (CA1/CA3 review, ~45 min)
```
Read AGENTS.md, then api/bots/issue_intel/adapter.py, agents.py and api/tests/issue_intel/test_adapter_and_multifunc.py, test_supervisor_agents.py.
Touch only those files.
1) adapter: find the counterpart inside classes too (methods), not only top-level functions; keep every other guard (signature, other nodes unchanged, size bounds) at class-body level.
2) adapter: wrap llm.invoke in try/except for provider errors (timeouts, rate limits) and return None (-> needs_human) instead of crashing backport_fix. Log the decision rationale and any guard that failed with logging (no print), so a reviewer sees why.
3) adapter: send only the counterpart function and the module imports, not the whole file (token cost); keep the rebuilt-file guards on the full file.
4) fix agent: include the source of the suspected function/file (from triage.suspected_function, located with ast_map.list_functions over the repo) in the prompt, and change FileEdit to a function-level replacement (path + function name + new function source) applied via the same AST guards as the adapter, instead of whole-file new_content.
5) Use `llm.with_structured_output(<Model>)` where the model supports it, falling back to the current JSON extraction.
Tests: method counterpart adapted; provider error -> None; the fix-agent prompt contains the function source; a whole-file rewrite is refused. Run the full suite. Do not commit.
```

## G11: RAG + eval honesty fixes (CA4/CA5 review, ~60 min)
```
Read AGENTS.md, then api/bots/issue_intel/rag/ (retriever.py, store.py, synthesizer.py, writeback.py), api/bots/issue_intel/eval/ and api/tests/issue_intel/test_rag_and_writeback.py, test_eval_scorecard.py.
Touch only those files.
1) Write-back leakage: review_and_writeback posts ALL scope sections in one Jira comment. Add `target_visibility: Scope` to WritebackState (default "public"; from the Jira issue). Only post sections whose scope is at or below the target visibility (public < internal < restricted). Show the dropped sections in the interrupt payload so the reviewer sees what is withheld.
2) Bind the token to the content: store sha256(comment) at issue time; add_jira_comment refuses if the posted comment's hash differs. Add a TTL (default 15 min) and require user_id from config (no "reviewer" default; raise if missing).
3) Retriever: surface the rerank fallback flag (return it or record it on the retriever as last_rerank_fallback) so traces can show it. Make embeddings required in IssueIntelRetriever (no silent HashEmbeddings default); tests pass HashEmbeddings explicitly.
4) Store: add `create_indexes(engine)` creating an HNSW index (vector_cosine_ops) on embedding and a GIN index on tsv, and set `SET LOCAL hnsw.iterative_scan = relaxed_order` in vector_search when the index exists (pgvector 0.8; document the filtered-ANN problem in a comment). Empty keyword query returns [] (not the "issue" fallback).
5) Eval honesty: (a) report `outcome_accuracy = matched / cases` and use it in the gate instead of fix_rate (keep fix_rate as info; BUG-08 is designed to fail); (b) label citation_validity as "deterministic synthesis" in the scorecard and add an optional `--llm` flag path that runs synthesis with a real model via core.llminfo (skipped offline); (c) align exit codes with the super-app gate convention, or document both in run_eval's module docstring and the scorecard.
Tests for each. Keep PATCH-POINTs CA4-a/b/c and CA5-a/b. Run the full suite. Do not commit.
```

---

## After the interview (deferred, not before Sat)
### G8: C++/C# controlled simulation (from BACKPORT_STORY_PREP §7)
```
Read AGENTS.md and docs/interview-sprint/BACKPORT_STORY_PREP.md §7. Build a small, offline C++/C# backport simulation in api/bots/issue_intel/lang/:
LanguageAdapter Protocol (list_functions, normalised_shape, qualified_key); TreeSitterAdapter for C++ and C# (tree-sitter + tree-sitter-language-pack); a RenameIndex (in-memory fake + Postgres table schema) mapping old -> new qualified names per changeset; class-qualified keys incl. parameter types; ties -> needs_human; an override scan for virtual/override methods. Compile and GUI oracles are fakes (Protocols). Fixtures: Shape/Square override, an area(int)/area(double) overload, a class renamed on an old branch. Offline tests only. Do not commit.
```

## Review log (Claude fills this in)
| Prompt | Gemini done | Claude reviewed | Notes |
|---|---|---|---|
| G1 | ☐ | ☐ | |
| G2 | ☐ | ☐ | |
| G3 | ☐ | ☐ | |
| G4 | ☐ | ☐ | |
| G5 | ☐ | ☐ | |
| G6 | ☐ | ☐ | |
| G7 | ☐ | ☐ | |
| G9 | ☐ | ☐ | |
| G10 | ☐ | ☐ | |
| G11 | ☐ | ☐ | |
