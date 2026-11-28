# ADR-009: The company profile, half-lives and tiers are config files, not CLI flags

- **Status:** Accepted, 27 Nov 2026 (fix pass). Not yet run.
- **Context:** The course's CLI takes `--name`, `--city`, `--country`, `--industry`, `--domain` and `--max-usd` for every run. Its half-lives and look-alikes live in code.
- **Options:**
  - (a) CLI flags for each run.
  - (b) JSON config files, versioned with the code, with environment variables pointing to alternatives.
- **Decision:** (b). `config/entity.json`, `config/fields.json` and `config/domain_tiers.json` hold the company profile, half-lives and tiers. Each has an environment override (`DILIGENCE_ENTITY`, `DILIGENCE_HALF_LIVES`, `DILIGENCE_TRUST_CONFIG`).
- **Why:** The identity anchors and look-alikes must be reviewed like any other data, and a run should not change them by accident. Flags for the budget stay as environment variables.
- **Consequences:** Changing the company means editing a file, not typing a flag. This is the course's "adapt it to your domain" step (Module 12).
- **Tests:** `tests/test_config.py` (bundled files load; notes ignored; bad values rejected).
- **Revisit when:** the learner runs many companies in batch and wants per-run profiles.
