# Fix pass brief: bring each project up to the site's scope and the Trip Buddy bar

Written 27 Nov 2026, after `QUALITY_AUDIT.md`. One agent fixes one project folder. **Do not run anything** (no pip, pytest, python, docker, az, git). Read, edit and write files only, and only inside your project folder.

## Read first
1. `excersices/AWS-Capstone-Projects/QUALITY_AUDIT.md`: your project's row, its line in "Top missing scope", any row in "Bugs to fix", and the "Cross-cutting issues".
2. **Your project's full site page(s)** in `/Users/raghuram/Documents/GitHub/balajiraghuram92.github.io/AWS-Capstone/<folder>/index.html`. This is the source of truth for scope. Read it as text: `sed -e 's/<[^>]*>/ /g' FILE | tr -s ' \n' | head -c 40000`, then continue with `tail -c +40001 | head -c 40000` until you reach the end. Read **all of it**.
3. `TEMPLATE.md`, `STAGES_TEMPLATE.md`, the "Coding & architecture rules" and "Architecture invariants" in `AGENTS.md`, and `excersices/Lab-project/Practice/TRIP_BUDDY_DESIGN_SUMMARY.md` (the depth bar).
4. Everything in your project folder.
Never read `.env` or `.env.txt`.

## Do, in this order
1. **Scope table.** Add a section "Scope from the site page" near the top of `docs/DESIGN.md`. It is a table: deliverable from the site → where we cover it (file, phase), or **out of scope** with a one-line reason. Every deliverable, lab, test, metric, milestone and rubric item on the page gets a row. "Out of scope" is allowed only for UI work, paid third-party services we cannot fake, or a learner decision already in `AGENTS.md` (for example Azure instead of AWS, LangChain instead of a vendor SDK). Write an ADR for each swap.
2. **Close the scope gaps.**
   - Core build items (the agents, tools, checks, metrics, gates and acceptance tests the page asks for) go into `docs/DESIGN.md`, a new or extended row in `docs/PHASES.md` marked **(extra)** if Trip Buddy lacks it, and **working reference code with offline tests** in `code/`.
   - Use the site's own fixtures, names and numbers where the page gives them (data packs, worked examples, test cases, thresholds). Mark fixtures as fictional when the site's data is fictional.
   - Items that need live infrastructure or a UI get design and phase rows plus a stage, and the code README says "reference code not written" for them.
3. **Fix the bugs** listed for your project in `QUALITY_AUDIT.md`, and add a test for each.
4. **Fix `docs/STAGES.md`:**
   - Every answer, hint and recall "points" must sit inside a `<details>` block. Search for any that are outside.
   - Every phase ends with the phase-end block (Evidence Ledger prompt and four interview questions with hints inside `<details>`).
   - Add stages for the new or changed phases, with all 13 blocks and **real line numbers** from the files as they are after your edits. Re-check line ranges in stages that point at files you changed.
5. **Fix the import order** so the phase-by-phase build works. `tests/conftest.py` and shared helpers must not import modules from later phases at the top. Import inside the fixture or the test, or split the helpers by phase. A Phase 1 test must collect when only Phase 1 files exist.
6. Fix the docs that the audit flagged as wrong (counts, test names, numbers, broken links). `TRIP_BUDDY_HANDOFF.md` lives at the repo root, so relative links must reach it from your file.
7. Update `code/README.md`: add a "Fix pass (27 Nov)" section with one line per change, the "Verify on first install" list, and the remaining open items.

## Rules
- Code rules from `TEMPLATE.md` stay: LangChain or LangGraph for LLM and embedding calls, `get_llm` and `get_embeddings` that fail fast, `user_id` only from the request, Decimal for money, no writes above `interrupt()`, offline tests with `GenericFakeChatModel` and the JSON-text path, modules under about 150 lines.
- Keep the existing design where it is sound. Extend it; don't rewrite it.
- Be specific in docs. Don't write "etc." or "as needed".

## Final report (under 200 words)
Scope rows added (covered / added / out of scope counts), the new code files, the bugs fixed, the STAGES fixes, what is still open, and an Evidence Ledger (Ran: none; Read statically: which files; Untested: everything).
