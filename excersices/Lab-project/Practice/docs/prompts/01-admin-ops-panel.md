# Prompt 1 — Reusable Opt-In Admin Ops Panel in React (`Practice/app/`)

> **When to run:** First (frontend only, zero Python edits).

```markdown
Read `AGENTS.md` first and follow every rule strictly. Do NOT edit any Python files under `excersices/Lab-project/Practice/api/` and do NOT read or print `.env`.

Your task: add a clean, reusable, **opt-in Admin Ops Panel** to the shared React multi-bot playground (`excersices/Lab-project/Practice/app/`) so Trip Buddy (and any future RAG capstone plugged into this UI) can trigger `POST /api/bots/<bot-id>/admin/ingest` from the dashboard without exposing DB or Azure credentials.

First read these live files to match existing types, styles, and patterns:
- `excersices/Lab-project/Practice/app/src/config/bots.ts`
- `excersices/Lab-project/Practice/app/src/api/types.ts`
- `excersices/Lab-project/Practice/app/src/api/httpClient.ts`
- `excersices/Lab-project/Practice/app/src/api/mockClient.ts`
- `excersices/Lab-project/Practice/app/src/components/SetupPanel.tsx`
- `excersices/Lab-project/Practice/app/src/styles.css`
- `excersices/Lab-project/Practice/api/bots/trip_buddy/router.py` (read-only — check the exact `/admin/ingest` route & response shape)

Make these exact changes:
1. **`config/bots.ts`:**
   - Add an optional `adminOps?: { supportsIngest: boolean }` field to `BotConfig` so non-RAG bots never render the Admin Ops UI.
   - Enable `adminOps: { supportsIngest: true }` on `trip-buddy`, and flip Trip Buddy's Phase 2–5 capabilities (`Durable checkpoints`, `Weather + tool calling`, `MCP tool server`, `A2A booking agent`) from `"planned"` to `"live"`.
2. **`api/types.ts`, `api/httpClient.ts`, `api/mockClient.ts`:**
   - Add `IngestResult` type (`status: string`, plus numeric summary fields returned by `ingest_pending_tips()`, e.g., `embedded?: number`, `batches?: number`, `[key: string]: unknown`) and add `triggerIngest(botId: string, adminKey: string): Promise<IngestResult>` to `BotApi`.
   - In `httpClient.ts`, call `POST /api/bots/${botId}/admin/ingest` with header `X-Admin-Key: adminKey`. Throw clear, user-friendly errors for `401`, `403`, and `503` (never leak raw stack traces).
   - In `mockClient.ts`, implement a realistic mock `triggerIngest` (small delay, returns `{ status: "ok", embedded: 5, batches: 1 }`).
3. **`components/AdminOpsPanel.tsx` + `components/SetupPanel.tsx` + `styles.css`:**
   - Create a reusable `<AdminOpsPanel botId={bot.id} />` component.
   - Render it inside a `<Collapsible title="Admin Ops">` block in `SetupPanel.tsx` **ONLY** when `bot.adminOps?.supportsIngest` is true.
   - Include:
     - A password-masked `Admin Key` input persisted **only in `sessionStorage`** (NEVER `localStorage`, NEVER hardcoded).
     - A **"Sync Embeddings"** button (disabled when key is empty or request is in-flight) with loading state, error alert banner, and success summary showing the returned counts + timestamp.
   - Keep styling consistent with `styles.css`.
4. **Verify:**
   - Run `npm run build` in `excersices/Lab-project/Practice/app` to verify TypeScript compilation and Vite bundling pass with 0 errors.
   - Report an **Evidence Ledger** (*Ran & Passed* / *Read Statically* / *Untested*) and list every modified/created file.
```
