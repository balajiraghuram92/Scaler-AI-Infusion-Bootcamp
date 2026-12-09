# localizer: build-time localization pipeline (foundation, LZ1 + LZ2 interfaces)

Work-story bot `localizer` (tracker: `docs/interview-sprint/WORK_STORIES_TRACKER.md` section 1B). This folder is the
deterministic, offline foundation. Everything LLM-facing sits behind a Protocol with a fake. No router is mounted yet,
and no storage layer exists yet (PostgreSQL + pgvector only, when it arrives).

All data is synthetic: package `com.example.loc`, fictional app, generic names (`ClientOrg`, `VendorTeamA`).

## Flow

catalog → pre-checks → **pass 1** Azure Translator v3 (HTML mode, masked) → validators V001–V012 →
**pass 2** small-model scan (score 1–5, issues, optional correction) → **pass 3** big-model batch, score only →
score-grouped review → done only when a pass-3 score exists → approve / return → snapshot → XLIFF (vendors) / CSV (clients).

## Labels

| Item | Label | Notes |
|---|---|---|
| Masking `notranslate` spans with `m0..mN` ids, ID-parity unmask | [REAL] | `masking.py`, `syntax.py` |
| Azure Translator v3 request (`textType=html`, key/region headers) | [REAL] | `translator_client.py`, plain `httpx` (non-LLM service) |
| Complex nested ICU (plural inside select) skips MT → human | [REAL] | `needs_human_skip` |
| Pass 2 scan and pass 3 batch score as LLM calls | [DESIGN] | Protocols in `scoring.py`, fakes only; real rubric is LZ2 |
| Global Batch (submit / poll / collect, 10k–50k word chunks) | [REAL] shape, [DESIGN] runtime | `batching.py` simulates it in memory |
| Validators V001–V012 as a hard gate, error caps score at 2 | [DESIGN] | `validators.py` |
| Hashed immutable source versions, stale flag not overwrite | [DESIGN] | `hashing.py`, `pipeline.stale_keys` |
| Cohen's kappa (quadratic weights) and agreement | [DESIGN] measurement | `calibration.py`; golden sets are synthetic |

## Layout

| File | Purpose |
|---|---|
| `models.py` | Pydantic v2 models (`SourceString`, `Draft`, `PassResult`, `Issue`, `ItemState`, `ItemResult`, `Glossary`, `GoldenSet`) and fixture loaders |
| `hashing.py` | `source_hash` (NFC then SHA-256), `is_stale` |
| `syntax.py` | Tag, brace and ICU grammar shared by masking and validators |
| `masking.py` | `mask` / `unmask`, `MaskParityError` |
| `validators.py` | V001–V012, `validate`, `cap_score` |
| `translator_client.py` | `AzureTranslatorClient` (env-driven, fails fast), `FakeTranslator`, `needs_human_skip` |
| `scoring.py` | `DraftScanner` and `BatchScorer` Protocols, fakes |
| `batching.py` | `chunk_by_words`, `BatchQueue` Protocol, `SimulatedBatchQueue` |
| `pipeline.py` | `run_pipeline`, `is_done`, `group_by_score`, `approve`, `return_item`, `stale_keys` |
| `calibration.py` | `agreement`, `cohens_kappa` |
| `exporters.py` | `to_xliff12`, `to_csv` |
| `fixtures/` | `catalog_en-US.json` (40 strings), `glossary.json`, `golden_ja-JP.json`, `golden_zh-CN.json` (30 items each, 7 flawed) |

PATCH-POINTs for the learner: `masking.py` (LZ1-a, ID parity), `validators.py` (LZ1-b, error cap),
`scoring.py` (LZ2-a, judge rubric), `calibration.py` (LZ2-b, metric).

## Run the tests

From `excersices/Lab-project/Practice/api`:

```bash
DATABASE_URL=postgresql+psycopg://postgres:postgres@127.0.0.1:5433/trip_buddy \
  python -m pytest -q -p no:cacheprovider tests/localizer
```

`DATABASE_URL` is only needed because the shared `api/tests/conftest.py` imports the core app. These tests make no DB
or network calls.

## Known gaps

- No storage or snapshot layer. Item state lives in memory (`ItemResult`). Approvals are not persisted.
- The judge rubric (LZ2-a) and the review interrupt are not built. The pass-2 `correction` is recorded, never applied.
- Word budgets: `word_count(text, locale)` uses whitespace tokens for Latin locales and non-space characters / 2
  (rounded up) for ja, zh and ko. It is a rough proxy, not a tokenizer. The budget counts the source text in its source
  locale (the en-US catalog today). It does not count target output.
- One item larger than `max_words` becomes its own over-budget chunk.
- Tag regex can match literal text such as `a<b and c>d`. Masking stays lossless, but validators may misread it.
- V008 can flag short brand-only strings as untranslated (false positive by design).
- CSV guard prefixes a `'` on cells starting with `=`, `+`, `-` or `@`. Tab and carriage-return leads are not guarded.
  Vendors that re-read the file with a formula engine may still see the `'` character.
- XLIFF 1.2 writes `source` and `target` only. There are no notes, phase or context elements.
- Preferred glossary terms are data only. Nothing checks them yet (judge work, LZ2).
- Golden sets are synthetic: 30 validator-catchable items per locale (7 flawed), plus 6 semantic items per locale
  (`validator_catchable: false`: wrong meaning, negation flipped, ja-JP register, domain term, truncation, literal idiom)
  that the validators must NOT flag. They show the judge is needed. They do not measure the judge itself; that needs
  the LZ2 rubric and kappa run.
- `bots/__init__.py` is not edited, so the bot is not registered. That is a later one-line change.
