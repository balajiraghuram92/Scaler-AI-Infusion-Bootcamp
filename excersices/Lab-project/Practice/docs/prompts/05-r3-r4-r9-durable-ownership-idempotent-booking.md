# Prompt 5: Durable thread ownership (R3) + database-enforced idempotent booking (R4 / C3) + typed resume (R9)

> **When to run:** after prompt 04. This is the "persistence and safety" sub-stage. It changes the DB schema, so it needs `psql` access to the local Postgres on port 5433.
> **Source:** enterprise review of 30 Nov 2026 (`TRIP_BUDDY_PLANNER_HANDOFF.md` §10, findings R3, R4, R9; open defect C3 in §4C).
> **Line numbers** were checked against `24ca949` on 1 Dec 2026. Re-read before editing.

```markdown
You are working in the repo `Scaler-AI-Infusion-Bootcamp`, project folder `excersices/Lab-project/Practice/` ("Trip Buddy").
Read `AGENTS.md` at the repo root first and follow it, with ONE explicit exception granted by the learner for this task:
**"edit it for me" applies to:** `api/bots/trip_buddy/store.py`, `api/bots/trip_buddy/router.py`, `api/bots/trip_buddy/graph.py`,
`api/booking_agent/main.py`, `api/core/users.py`, `infra/main.bicep` (one line, see R3 step 6), `api/README.md`, `infra/README.md`.
Never read/print/commit `.env`. Do NOT commit. Seed DATA must never be committed as `.sql`/Python (AGENTS.md); schema DDL documented in a README is fine.
There are no migrations (Alembic) in this project yet: document each DDL statement in `api/README.md` under a new "Schema changes" section and run it with `psql`.

## Context
- API = FastAPI (`api/main.py`) mounting `bots/trip_buddy/router.py` at `/api/bots/trip-buddy`. Graph state is durable in Postgres (`AsyncPostgresSaver`).
- Auth today: `X-User-Id` header -> `core.users.get_current_user` (users table lookup). Entra ID comes later (Phase 6c); keep the dependency boundary so it can be swapped.
- Azure Container Apps runs the api with `minReplicas: 0` (scale to zero). `infra/main.bicep` was temporarily capped to `maxReplicas: 1` because of R3.
- Booking can go two ways (`graph.py:394-432` `book_trip`): A2A HTTP call to `booking_agent/main.py` when `BOOKING_AGENT_URL` is set, else local `store.save_booking`.
  The A2A client retries up to 3 times (`graph.py:373-390`) and sends `Idempotency-Key: payload_hash`.

## R3 (High): thread ownership lives in process memory
`router.py:26` `_THREAD_OWNERS: dict[str, str] = {}` and `router.py:40-44` `_check_thread_owner`.
Failure modes: after a restart / scale-to-zero / second replica the dict is empty, so ANY authenticated user who sends an existing `thread_id`
becomes its owner and can resume someone else's pending approval (cross-user access). It also grows without bound. Design summary §9 requires a stateless api.

### Required changes
1. DDL (document + run):
   ```
   CREATE TABLE IF NOT EXISTS thread_owners (
     thread_id  TEXT PRIMARY KEY,
     user_id    UUID NOT NULL REFERENCES users(user_id),
     created_at TIMESTAMPTZ NOT NULL DEFAULT now()
   );
   ```
2. ORM model `ThreadOwner` in `store.py` (columns as above; `created_at` with `server_default=text("now()")`).
3. Replace the dict with a sync function in `store.py`:
   `claim_thread(thread_id: str, user_id: uuid.UUID) -> bool` — atomic claim-or-check in ONE statement round trip:
   `sqlalchemy.dialects.postgresql.insert(ThreadOwner).values(...).on_conflict_do_nothing(index_elements=["thread_id"])`, commit,
   then `db.get(ThreadOwner, thread_id)` and return `owner.user_id == user_id`. (Insert-first, not select-then-insert, so two concurrent first requests cannot both win.)
4. `router.py`: delete `_THREAD_OWNERS` and `_check_thread_owner`. Add an async FastAPI-free helper
   `async def _require_thread_owner(thread_id: str, user: User) -> None` that runs `claim_thread` via `asyncio.to_thread` and raises
   `HTTPException(403, "Thread belongs to another user")` when it returns False. Call it at the top of `/chat` and `/resume`.
   `/resume` must NOT claim an unknown thread: add `thread_owner(thread_id) -> uuid.UUID | None` in store.py and, in `/resume`, return 404 "Unknown thread" when None, 403 when different.
5. Update the existing test `test_thread_ownership_and_message_length_guard` (`api/tests/test_trip_buddy.py:110`) which imports `_THREAD_OWNERS`: monkeypatch `store.claim_thread` / `router` usage with an in-memory fake that mimics the atomic contract, and assert 403 for a second user.
6. `infra/main.bicep`: once the above is in, set the api `scale.maxReplicas` back to `3` and delete the "Keep api at one replica…" comment. Update `infra/README.md` "Known limits" accordingly.

## R4 (High, = defect C3): concurrent double booking
- `store.py:131-153` `save_booking` always inserts; the local (non-A2A) path has no replay check at all.
- `booking_agent/main.py:136-153` does SELECT existing, then (outside that session) `save_booking` INSERT: two concurrent requests (double click, A2A retry after a timeout whose first attempt actually committed, two booking-agent replicas) both see "no row" and both insert.
- The `bookings` table has no `UNIQUE(user_id, payload_hash)`.

### Required changes
1. DDL (document + run). First check for existing duplicates and report them instead of deleting anything:
   ```
   SELECT user_id, payload_hash, count(*) FROM bookings GROUP BY 1,2 HAVING count(*) > 1;
   CREATE UNIQUE INDEX IF NOT EXISTS ux_bookings_user_payload ON bookings (user_id, payload_hash);
   ```
   If duplicates exist, STOP and report them to the learner; do not delete rows.
2. ORM: add `__table_args__ = (UniqueConstraint("user_id", "payload_hash", name="ux_bookings_user_payload"),)` to `Booking` so the model documents the invariant.
3. `store.py`: new `save_booking_idempotent(user_id: uuid.UUID, payload: dict[str, Any]) -> tuple[str, bool]` returning `(confirmation_code, replayed)`:
   - keep the existing `hmac.compare_digest` payload_hash verification (`store.py:132-135`) and fix the typo "pyaload".
   - `insert(Booking).values(...).on_conflict_do_nothing(index_elements=["user_id", "payload_hash"]).returning(Booking.booking_id)`; commit.
   - if a row id came back -> `(code, False)`; else select the existing row by `(user_id, payload_hash)` -> `(code, True)`.
   - code format unchanged: `f"TB-{str(booking_id)[:8].upper()}"`.
   - keep `save_booking(user_id, payload) -> str` as a thin wrapper returning only the code, so `graph.book_trip` keeps working unchanged.
4. `booking_agent/main.py`: keep steps 1–2 (hash check, zero-trust price check). Replace steps 3–4 (lines 136-160) with one call to
   `save_booking_idempotent` and return `idempotent_replay=replayed`. Remove the now-unused `Booking`/`select` imports if nothing else needs them.
5. Do not change the A2A response shape (`task_id, status, confirmation_code, payload_hash, idempotent_replay`).

## R9 (Medium): `/resume` accepts anything
- `router.py:37` `resume: dict[str, Any]`: any unknown action (`{"action":"aprove"}`) is silently treated as a reject by `graph.py:337-357`, burning a re-plan.
- `router.py:176` `if pending_ids and ...`: when nothing is pending the resume is still accepted and replays `Command(resume=...)` into a finished thread.
- The approval interrupt can be answered with an onboarding action and vice versa.

### Required changes
1. Typed bodies mirroring the UI contract in `app/src/api/types.ts:58-61` (do not change the UI):
   `ApproveResume(action: Literal["approve"])`, `RejectResume(action: Literal["reject"], feedback: str = Field("", max_length=300))`,
   `SubmitResume(action: Literal["submit"], values: dict[str, str])` (cap: at most 10 keys, each value max 200 chars, via a `field_validator`),
   `SkipResume(action: Literal["skip"])`. Then `resume: Annotated[ApproveResume | RejectResume | SubmitResume | SkipResume, Field(discriminator="action")]`.
   Unknown actions now get FastAPI's 422 automatically.
2. Build `pending = {intr.value["id"]: intr.value.get("kind") for task in snapshot.tasks or () for intr in task.interrupts or () if isinstance(intr.value, dict)}`.
   - `if not pending:` -> 409 "No pending question on this thread".
   - `if req.interrupt_id not in pending:` -> 409 "Stale or mismatched interrupt_id" (keep message).
   - kind check: `approval` accepts only approve/reject; `input` accepts only submit/skip; otherwise 422 "Action does not match the pending question".
3. Pass `Command(resume=req.resume.model_dump())` so graph nodes still receive plain dicts.
4. Order inside `/resume`: ownership check (R3) -> snapshot -> pending/kind checks -> stream.

## Tests (agents may author these)
New file `api/tests/test_persistence_and_resume.py`:
- Offline (always run): router tests with `fastapi.testclient.TestClient` on a small `FastAPI()` that includes `router`, `app.dependency_overrides[get_current_user]` returning a `SimpleNamespace(user_id=uuid, display_name="t")`,
  and `app.state.trip_graph` set to a fake object whose `aget_state` returns `SimpleNamespace(values={}, tasks=[SimpleNamespace(interrupts=[SimpleNamespace(value={"id":"int-1","kind":"approval"})])])`.
  Monkeypatch `store.claim_thread`/`store.thread_owner` with an in-memory fake. Assert:
  unknown action -> 422; no pending -> 409; wrong interrupt id -> 409; `submit` against an approval -> 422; second user on same thread -> 403; unknown thread on /resume -> 404.
- Integration (skip unless `TEST_DATABASE_URL` is set; `pytest.mark.skipif`): against a throwaway database with the DDL applied,
  (a) call `save_booking_idempotent` twice with the same payload -> same code, second `replayed=True`, one row;
  (b) 8 threads via `concurrent.futures.ThreadPoolExecutor` calling it at once -> exactly one row, exactly one `replayed=False`;
  (c) `claim_thread` from two users concurrently -> exactly one True.
  Never point `TEST_DATABASE_URL` at the learner's main `trip_buddy` DB; create `trip_buddy_test` with `createdb` and apply only the schema needed.

## Verify
1. `cd api && DATABASE_URL=postgresql+psycopg://u:p@localhost:5433/x pytest -q tests/` (offline set passes).
2. With Postgres up: run the DDL via `psql "$DATABASE_URL_PSQL"` (ask the learner for the psql connection; never read `.env` values), then `TEST_DATABASE_URL=... pytest -q -k "idempotent or claim"`.
3. Manual: start api, open the UI as user A, copy the thread id, send `/resume` with user B's `X-User-Id` via curl -> 403; restart uvicorn and repeat -> still 403 (this is the restart case R3 was about).
4. `grep -rn "_THREAD_OWNERS" api/` returns nothing.

## Deliverable
Files changed + one-line reasons, the DDL you ran (and its output), pytest output, an Evidence Ledger (*Ran & Passed* / *Read statically* / *Untested*),
and update `TRIP_BUDDY_PLANNER_HANDOFF.md` §4C: C3 -> closed only if the integration concurrency test actually ran and passed; otherwise "code done, unverified".
```

## Optional Part E (stretch, separate run): signed approval token (review R10, interview Q1)
Paste after the prompt above only if the learner wants it in the same session:

```markdown
Stretch: the approval binds an UNKEYED SHA-256 `payload_hash` (`store.py:52-55`). Anyone who can call the booking agent can compute a valid hash, so it proves integrity, not approval.
Design (write it first as `docs/adr/007-signed-approval-token.md`, then implement only if the learner approves the ADR):
- `APPROVAL_SIGNING_KEY` env (fail fast at startup if `BOOKING_AGENT_URL` is set and the key is missing; add a `@secure()` Bicep param mirroring `bookingAgentSecret`, set on api + booking-agent apps, and a `secrets.APPROVAL_SIGNING_KEY` line in the workflow next to `BOOKING_AGENT_SECRET`).
- When the user clicks Approve (inside `book_trip`, i.e. AFTER the interrupt, so not a write above `interrupt()`), mint `approval_token = base64url(hmac_sha256(key, f"{user_id}|{payload_hash}|{exp}")) + "." + exp` with exp = now + 300 s.
- Booking agent verifies the HMAC with `hmac.compare_digest`, checks `exp`, and checks the `user_id` in the token matches the request. Reject with 401 on failure.
- Keep `payload_hash` as the idempotency key (unchanged).
- Tests: valid token passes; tampered user_id / expired / wrong key -> 401.
```
