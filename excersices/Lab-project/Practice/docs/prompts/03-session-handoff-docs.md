# Prompt 3 — Persist Rules & Close Out Trip Buddy Session-End Handoff (Docs Only)

> **When to run:** Third (after Prompts 1 & 2 are reviewed and committed).

```markdown
Read `AGENTS.md`, `excersices/Lab-project/Practice/TRIP_BUDDY_PLANNER_HANDOFF.md`, and `excersices/Lab-project/Practice/TRIP_BUDDY_DESIGN_SUMMARY.md`. Edit markdown documentation files ONLY — do NOT edit any Python, TypeScript, Bicep, or workflow files.

Perform the mandatory Session-End Handoff Protocol:
1. **Update `AGENTS.md`:**
   - Under `## Rules` (near the two-tier testing rule), persist the learner's **Agent-Built Reusable Ops/Admin UI** rule:
     - Agents may build/maintain reusable React Ops/Admin UI panels (e.g., `AdminOpsPanel.tsx`) wired to an opt-in FastAPI contract (`POST /api/bots/<id>/admin/ingest`, optional `GET /admin/status`).
     - Never force the Ops/RAG panel onto non-RAG capstones, and never place DB or Azure credentials in frontend code (use `sessionStorage` `X-Admin-Key` locally -> Entra ID RBAC on Azure; use GitHub Actions `workflow_dispatch` + OIDC for cloud infra ops like start/stop Postgres and teardown).
   - Update `## Progress` for Trip Buddy to reflect Phases 0–6b complete (including Phase 3 ReAct/streaming, Phase 4 MCP, Phase 5 A2A, Phase 6a containers, Phase 6b pytest + `eval_generation.py` + Bicep + GitHub Actions OIDC + React Admin Ops Panel), noting that local live DB/Azure E2E testing and Azure cloud push (Phase 6c) are the remaining verification steps before moving to Batch 1 Capstone **P21 AI Tutor**.
2. **Update `excersices/Lab-project/Practice/TRIP_BUDDY_PLANNER_HANDOFF.md`:**
   - Re-read live files under `Practice/api/` and `Practice/infra/` so file line counts and statuses in §4 are 100% accurate.
   - Mark §4C defects closed in code (`C1, C3, C4, C7, C8, C9, C10, C11, C12` with exact notes on what is verified offline vs deferred to live E2E; keep `C2` noted for Phase 6c Easy Auth/Entra).
   - Refresh §8 Git Snapshot using `git log --oneline -10` and `git status -s`.
   - Append a dated **§10 Session Log** entry (following the exact §10 entry format) summarizing everything completed, ran vs read-only, defects closed, and next step.
3. **Update `excersices/Lab-project/Practice/TRIP_BUDDY_DESIGN_SUMMARY.md`:**
   - Bring the current status / milestones summary in sync with Phases 0–6b.
4. **Secret safety check:**
   - Confirm ZERO `.env` secret values appear in any modified markdown file.
   - End with an **Evidence Ledger**.
```
