# Backport story prep (for the Friday 11 Dec interview session)

Sources: the learner's own account (9 Dec 2026, sanitised, no client names) plus the concept cards for `api/bots/issue_intel/ast_map.py` and `backport.py`. Resume numbers stay final: **2–3 weeks saved per case on an ~8-week cycle**. Use synthetic names in examples (Acme Engine, ACME-123).

## 1. The real workflow (what you actually built)
- **Input:** a Jira ticket with the bug description, a **repro zip**, the affected versions and branches, and the trunk PR.
- **Code:** mostly **C++ and C#**. The product is a **3D interactive application**, so most bugs are **visual**. There are also compiler and runtime bugs, and the codebase reports those clearly.

1. **Read the trunk PR.** Were tests added? Does the test file/folder exist on the target branch? Find where the test goes. **Compile** to catch missing includes, usings or dependencies.
2. **Rename-lineage mining (offline, took months).** Several Claude Code agents on several EC2 instances went through the Git history and saved:
   - **file renames:** which changeset, and the from/to path;
   - **function renames:** which changesets renamed or changed each function, with the PR.
   Commit-message conventions recorded what was done, which gave a **~80% hit rate** on finding the right changesets.
3. **Visual reproduction on platform devices.** An agent (Claude Code / Codex) reads the bug image → build → deploy to the device → before/after screenshots → **semantic segmentation + pixel mapping** to find exactly which region shows the bug. This reuses the earlier OCR work done before localization.
4. All of this fed **automated test creation**. Early on, developers wrote the trunk tests, which made the backport tests easier.

## 2. Real system vs the prototype

| Step | Prototype (`backport.py`) | Real system | Stronger |
|---|---|---|---|
| Input | A fix sha plus a branch list | Jira: description, repro zip, versions/branches, trunk PR | Real |
| Find the test | Diff the fix commit for new `test_*` functions | Agent reads the PR, checks the test path on the branch, finds where to insert | Equal |
| Find the function | Computed per run: exact name, then AST shape (`ast_map.py`, threshold 0.6) | **Precomputed rename-lineage index** mined by agents, ~80% hit rate | **Real** (computed once, reused, auditable) |
| Gate before running | `ast.parse` on the ported test | **Compile** gate (includes, usings, dependencies) | **Real** |
| Proof the bug exists | A unit test must fail before the fix | Device build + **screenshot diff + segmentation + pixel mapping** | **Real** (visual bugs) |
| Languages | Python | C++ and C# | Real |

**Story spine:** *"An offline lineage index answered ~80% of 'where is this function now?'. For the rest I'd add structural matching on the syntax tree with tree-sitter, give up to a human on ties, and only mark a branch done with before/after evidence: a failing-then-passing test, or a visual diff."*

## 3. Concepts to be ready on
- **Bug reproduces first, then fix, then verify.** Never "fix" a branch where you can't show the bug.
- **Outcomes:** `clean` (cherry-pick applied), `adapted` (conflict rewritten by the adapter), `needs_human` (no counterpart / not reproduced / adapter declined or changed nothing / tests fail).
- **The adapter is injected** (`Adapter = Callable[[patch, Match, file_source], str | None]`). A fake in tests and the LLM in real runs, and the engine can't tell the difference.
- **Guard:** an adapter that returns the file unchanged counts as a failure, not a success.
- **AST normalisation** (`_Normaliser`): erase names, constants, annotations and docstrings, keep the structure, compare with `difflib` (`autojunk=False`). `copy.deepcopy` first, because the transformer changes nodes in place.
- **Dataclass vs Pydantic:** dataclasses for trusted internal values (`Match`, `FixTarget`). Pydantic at boundaries: checkpoints, API, LLM output (`BranchResult`).
- **Multi-language:** Python `ast` is Python-only. Use tree-sitter for C++/C#/Java/JS with one API and error tolerance. Clang (C++) and Roslyn (C#) give exact, type-aware answers. Git rename detection (`git log --follow -M`, `git log -L :func:file`) and LSP symbols are cheap first signals.
- **C++ overriding / `virtual`:** runtime dispatch doesn't matter for backporting. The diff says which *definition* changed. Match on the **qualified signature** (`ns::Class::method(param types) const`), treat **ties as `needs_human`**, and **scan overrides** for the same bug pattern (Clang `overridden_methods`, clangd "find implementations"). Reachability needs a call graph or runtime evidence.

## 4. Honest limits of the prototype (say them before the interviewer does)
1. A ported test failing for the **wrong reason** (`ImportError`/`NameError`) counts as "reproduced" (`backport.py:220`). The fix: require an assertion failure.
2. The test file's **imports are dropped**; only the test bodies are kept (`backport.py:94`, `:122`).
3. Matching uses the **bare name**, so the first match wins (two classes with `total()` are ambiguous), and there's no tie check.
4. `shape_hash` is computed but not used as a fast path.
5. Branches run **sequentially** in one working copy (parallel would need one `git worktree` per branch); stale `backport/*` branches are left behind on `needs_human`.
6. Python only. C++ without the preprocessor (`#ifdef`, macros) is approximate in tree-sitter.

## 5. Cross-questions to prepare (answer these before Friday)
| # | Question | Your answer |
|---|---|---|
| 1 | The ~80% hit rate: out of how many renames or backports, and how was a found rename checked (agents can make one up)? | **~80% = the share of cross-branch changes that were structural (file rename, function rename, function moved to another file, functions merged into one)** and captured in the lineage table. History before the Mercurial → Git migration was a dump, so it was mined; after the migration every commit was recorded, and devs wrote the rename/move in the PR or commit message. **Checking:** humans reviewed agent flags at first. Later a stronger model (Sonnet → Opus → GPT-5.5/5.6) verified each rename row against the changeset's git diff, plus tree-sitter with Clang metadata. **Stability guard:** a fix whose backport would change too much (big conflicts, stability risk) is **not backported**. Most of these were fixes for new behaviour that didn't exist on old branches. |
| 2 | What happened to the other ~20%? Human, LLM search, or a fallback? | **HITL.** About **90% of those were advised not to backport**. The rest were decided case by case from the PR and how important the change was. |
| 3 | How was the history split across agents and EC2 (by repo, by time range)? Cost? Where was the index stored, and how was it kept up to date? | Several **8 GB EC2** instances, split **by trunk PR**: scan the PR → its changesets → commit messages + git diff → the agent flags rename/move/merge. **Stages 1–2: a manual team reviewed each flag** in a basic Python dashboard (right/wrong). After some sprints it was **event-driven**: when a PR merged, any rename was written to the DB (table: PR, changesets, fine-grained details; an agent reads the changeset when needed). **Timeline:** slow in early 2024, near-automatic by end of 2025. **Tracked:** success rate, the internal Jira board of agent-raised tickets, and team hours spent. |
| 4 | Visual diffs are noisy (animation, lighting, anti-aliasing, GPU). How did you avoid false positives? Fixed camera/seed/frame, masks, thresholds? Which segmentation model, and why? | **Not a new system.** The client already had a stable **GUI test framework and build system** that takes snapshots at the right moments and checks whether a bug is fixed. A **`GUI` tag on the Jira ticket** means a GUI test already exists. The agent only **triggers that builder, pulls the images and checks them** (segmentation + pixel mapping to point at the bug region). Determinism and timing are owned by that framework, not by the agent. §5b is only for *"how would you improve it?"* |
| 5 | Compile gate for C++: full or incremental builds? Time per branch? | In-house build tool on **CMake + Perl**. It supported incremental builds, but we ran **clean builds**, because the C++ object model is mapped to C# through **generated C++ bindings**, and stale generated bindings break incremental builds. **No new build system:** we reused the existing stable CI/CD pipeline's build artifacts, kept in a **10-day artifact cache**. About **80% of the time** a build near the bug's changeset was already in the cache, so repro ran directly on it. On a cache miss we moved to the next newer build. Once the bug was confirmed, a **bisection agent** found the first bad version. Bisection used to be manual and is now automated. |
| 6 | How did results reach people (PR, Jira comment, Slack), and who approved them? | **Answered 10 Dec, see §10.** Backport dashboard + reused internal CI status page (PR link, LLM-judge confidence) + Slack bot notifications; engineers claim a case before verifying. |
| 7 | How many LTS branches per fix, typically? | |

### Feedback on answers 1–3 (blunt)
- **Lead with the definition.** Answer 1 mixes three things. Say it in one line: *"~80% of cross-branch changes were structural (rename, move, merge) and the lineage table covered them; the other ~20% were behaviour rewrites or deprecations, which went to a human."* Then give the detail.
- **"The model was intelligent enough to know the row was right" will be challenged.** Back it with the measurement you had: the human-reviewed flags in stages 1–2 gave you the **precision** of the agent flags. Know a rough number (for example "x% of flags confirmed by reviewers"), or say "we measured precision on the reviewed sample before we automated it".
- **Keep the model timeline consistent with the resume.** The resume says the production service ran on **Azure OpenAI GPT-4o → GPT-4.1**. Present Sonnet / Opus / GPT-5.x as the **coding agents (Claude Code / Codex) used for offline mining and verification**, not as the production service model. Otherwise it sounds like a contradiction.
- **Name the stability guard as a rule** with its inputs: *"skip the backport if the adapted diff exceeds N lines or N files, touches a public API, or conflicts in more than one module."* Be ready to say what N was, or how you would pick it.
- **Answer 2 is a strong data point.** About 90% of the HITL cases were "don't backport", which shows the system avoided low-value risky work rather than forcing automation. Say it as *"the human step mostly decided not to backport, which is the right call for risky behaviour changes."*
- **Answer 3: say "event-driven on PR merge"** and **"human-labelled, then automated"**. Those are the senior keywords. Tie the hours tracked to the resume number (2–3 weeks saved per case on an ~8-week cycle).
- Say **tree-sitter** ("tree-splitter" is a slip to avoid).

### Feedback on answer 5
- **Strong point: reusing CI artifacts instead of building.** Say it as *"we treated the CI pipeline's build artifacts as the test fixture: no compile on the hot path in ~80% of cases."* Senior interviewers like reuse over a new system.
- **Explain the clean-build choice in one line:** *"the C++ to C# bindings are generated code; incremental builds risked stale bindings, so correctness beat speed."* Know a rough clean-build time; you will be asked.
- **Risk to name: a cache miss means a newer build.** A newer build may already contain unrelated changes that hide or change the bug. That's exactly why the bisection agent confirms the first bad version afterwards. Say this before they do.
- **Bisection agent, be ready on:**
  - steps ≈ log2(number of builds in the range);
  - the oracle checked at each step (test or visual diff from §5b);
  - flaky results handled as `git bisect skip` with retries;
  - prefer cached artifacts at each step, and build only on a miss;
  - output = first bad changeset → linked to the lineage table and the PR.
- **Interview line:** *"Repro ran on cached CI artifacts nearest the bug's changeset (~80% hit, 10-day retention). Clean builds only on a miss, because of the generated C++/C# bindings. Then an automated bisection agent pinned the first bad version, which fed the backport decision."*

## 5b. Visual repro: only if asked "how would you improve it?" (agent proposal, not what was built)
**What was built (say this first):** the agent reused the client's existing GUI test framework (snapshots at the right time, deterministic by design). The `GUI` tag on the Jira ticket routed it there; the agent triggered the builder, pulled the images and checked them. **Interview line:** *"I didn't rebuild visual testing. The agent routed GUI-tagged tickets to the existing snapshot framework and only orchestrated it: trigger, pull, compare, report."*

If asked how to harden it:
**Goal of the visual check:** the bug is **visible before** the fix, **gone after** it, and **nothing else changed**.

1. **Make the capture deterministic first** (this removes most false positives):
   - fixed build config, scene, camera pose and random seed;
   - frozen time (fixed timestep, capture at tick N, animations paused);
   - turn off temporal effects (TAA, motion blur, dynamic resolution);
   - the same device and GPU driver for every branch;
   - capture several frames and take the **median**, which removes flicker;
   - replay the input script from the repro zip.
2. **Measure the noise floor:** render the **same build twice** and diff it. Every threshold must sit above that noise, tracked per device.
3. **Compare three images:** branch **before** vs branch **after** vs the **trunk-fixed reference**. The expected result is before ≠ reference in the bug region, after ≈ reference.
4. **Layer the diff metrics:**
   - per-pixel ΔE in LAB colour space with a tolerance;
   - **SSIM / MS-SSIM** for structure;
   - **NVIDIA FLIP** or LPIPS for perceptual differences (FLIP is designed for rendered images).
5. **Locate the region precisely. The biggest upgrade: use the engine's own buffers instead of a learned model.** Render an **object-ID / instance buffer** and a depth buffer next to the colour frame. Each differing pixel then maps *exactly* to a mesh, material or shader, and from there to the code owner. Keep learned segmentation (SAM, Mask2Former) only for cases with no engine hooks, such as device screenshots and video.
6. **Mask dynamic regions:** clocks, particles, UI counters. Keep them in an ignore list per scene.
7. **Decision rule:** pass only if all three hold. Calibrate the thresholds on a labelled set of past visual bugs and measure precision and recall.
   - diff in the bug region **before** > T1 (the bug is visible),
   - diff in the bug region **after** < T2 (it's gone),
   - diff **outside** the region < T3 (nothing else broke).
8. **A vision model as a second opinion, never the gate:** give it the before/after crops, a heatmap and the bug text, and ask *"does this match the reported bug?"*. Score it against human labels (Cohen's kappa) before trusting it. The deterministic metrics stay the release gate.
9. **Flakiness and ops:** retry up to N, quarantine flaky scenes, store frames and heatmaps in blob storage under the run id, and attach a heatmap overlay to the PR or Jira ticket.
10. **Numbers to quote:** oracle precision/recall vs human labels, the false-positive rate on no-change runs, time per repro, and device-farm cost per backport.

**Interview line:** *"I made capture deterministic, measured the noise floor, and used the engine's object-ID buffer so every differing pixel maps to an exact object. The gate is three conditions: the bug region differs before the fix, matches after, and nothing outside it changed. A vision model is only a second opinion, calibrated against human labels."*

## 6. Interview lines
- **ast_map:** *"It finds the same function on an old branch after a rename or move: erase names and values from the syntax tree and compare only the structure."*
- **backport:** *"Per branch: find the counterpart, port the regression test, prove the bug exists, cherry-pick or hand the conflict to a pluggable adapter, prove the fix and run the full suite. Without that evidence, it goes to a human."*
- **Multi-language:** *"`ast_map` is the Python adapter of a pluggable design; tree-sitter behind the same protocol for C++/C#, with Clang or Roslyn where I need type-aware answers."*
- **Dataclass vs Pydantic:** *"Dataclasses for internal trusted values; Pydantic where data is untrusted or serialised."*

## 7. Queued build (Gemini implements, agent reviews), mirroring the real system
**Decision (9 Dec): deferred until after the 12 Dec interview.** The real-workflow answers above are enough for the story. Spend the prep time on Python coding, CI/CD/MLOps and ML fundamentals. Afterwards, build a tiny controlled C++/C# simulation: tree-sitter parse plus a rename-lineage table lookup plus a qualified-name tie → `needs_human`, with no compiler and the build and GUI oracles faked.
1. `RenameIndex`: mine `git log -M --follow` and commit-message patterns into Postgres; look up a function's location per branch.
2. Structural fallback: tree-sitter C++/C#, class-qualified keys, ties → `needs_human`, override scan.
3. `ReproOracle` protocol: `TestOracle` (pytest today) and `VisualOracle` (before/after image diff + region mask, SSIM threshold, fake renderer in tests).
4. Compile gate step, plus fixes for limits 1 and 2 above.

## §8 New real-project details (learner recall answers, 10 Dec)
- **Conflict ladder:** cherry-pick → if not clean, **KDiff3 automated merge** resolves most conflicts → remaining conflicted files handled with tree-sitter/AST-aware resolution → LLM only for what is still unresolved. Say it as: "cheapest deterministic tool first; LLM only on the residue."
- **`check_rename_history` MCP tool:** the agent's instructions say: if cherry-pick fails *or* applies but the build has compiler errors, call `check_rename_history(method)` first. It queries two tables (rename changesets, feature-upgrade changesets). If not found, fall back to **Clang metadata** files for old/new name relations.
- Interview gaps to close: give the *share* resolved at each rung (e.g. KDiff3 X%, lineage ~80% of the rest), and who/what verifies an LLM-resolved conflict (compile + tests + GUI framework + human review).

> **Flow (10 Dec):** read the prototype card → compare with the real project or probe the concept → answer. Interview answers are framed on the real system; the prototype is study material.

## §9 Real C++/C# pain points in backport automation (learner, 10 Dec)
Confirmed by the learner: **macros, `#ifdef` platform branches, templates (the worst), and C# partial classes** caused the most backport-automation issues.
| Pain point | Why tree-sitter alone fails | Typical mitigation (learner: mark which you did ✓ and add numbers) |
|---|---|---|
| Macros | Tree-sitter parses unexpanded source; a macro can hide a function or its signature | Clang preprocessed view / `compile_commands.json`; treat macro-touching hunks as needs_human |
| `#ifdef` branches | One file = several programs per platform; a match may sit in an inactive branch | Build/parse per platform config; verify on every platform build in CI |
| Templates | Errors only appear at instantiation; tree-sitter sees no instantiation; error messages huge | Rely on the clean build as the oracle; feed the LLM the *first* compiler error, trimmed; Clang AST for specialisations |
| C# partial classes | A class is split across files (often generated + handwritten); a member may move between parts | Roslyn semantic model / symbol search across the project instead of per-file matching |
- Interview story shape: problem → what broke in automation → how detected (build/CI/GUI test) → mitigation → result (share of tickets affected / moved to HITL).

## §10 Pipeline shape, dashboard and HITL hand-off (learner, 10 Dec)
- **Mostly a deterministic pipeline; the LLM handles only what breaks.** Each case runs fixed steps automatically. When a step breaks, it is first fixed from extracted data if possible. Otherwise an **evidence packet** goes into the `interrupt()` payload: trunk PR, changesets, function names, semantically similar functions in other classes, and related Slack messages.
- **Backport dashboard:** a chat-like interface where each case is a pipeline run rather than a chat session. Adding a case triggers the pipeline automatically.
- **Status tracking:** reused the client's **internal CI/CD build-status page** (migrated from a legacy CI to a newer one). It shows port completion, the PR, and a **confidence score from an LLM-as-judge stage**. Failed runs show every detail needed to take over.
- **Slack bot:** notifies on finished or failed runs.
- **Claim / lock:** whoever picks a case changes its status, so two engineers never verify the same case.
- ⚠️ **Never name the client's internal CI systems in the interview.** Say "the client's internal CI system".
- Probes to prepare:
  (a) what the judge sees and how its confidence was calibrated against human verdicts;
  (b) is the claim atomic (conditional DB update `WHERE status='open'`) and is there a lease timeout for abandoned claims;
  (c) what share of cases needed the evidence packet versus finished end-to-end.
