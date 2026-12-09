# localizer: tracker

Chunk status lives in `docs/interview-sprint/WORK_STORIES_TRACKER.md` (rows LZ1 and LZ2). This file records what was run.

| Chunk | Status | Offline tests | Notes |
|---|---|---|---|
| LZ1 foundation (catalog, masking, V001–V012, translator client, batch simulation, pipeline, done-guard, CJK word budget, CSV formula guard) | ◐ built, tests green | 54 passed (`tests/localizer`) | PATCH-POINTs LZ1-a, LZ1-b. No storage, no router. Golden sets: 30 catchable + 6 semantic items per locale. |
| LZ2 judge, calibration, review queue, export, register | ◐ calibration and exporters built | included in the 49 | PATCH-POINTs LZ2-a (judge rubric, not built), LZ2-b (kappa). Review interrupt, bot registration and live Translator run not done. |

## Open
- Judge rubric (LZ2-a) and its scoring prompts (AI chunk, learner-written).
- Persistence: PostgreSQL + pgvector for items, approvals and snapshots.
- Register `localizer` in `api/bots/__init__.py` and `app/src/config/bots.ts` as a separate small commit.
- Live Azure Translator run (needs `AZURE_TRANSLATOR_*` in `.env`, not checked here).
