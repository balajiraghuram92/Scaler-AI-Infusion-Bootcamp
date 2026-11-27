# Deploy it yourself (p17): code

Nine numbered Bash scripts (01 to 07, 10 and 99) that take the p15 inventory app from an empty Azure subscription to a public chat URL, then delete it. Each script does one job. Run them in order, one at a time, and read each one before you run it.

The API has internal ingress. Only the web app, inside the same Container Apps environment, can call it. Phases 9, 11 and 12 in `docs/PHASES.md` (seed, troubleshooting, private networking) are commands and checks, not scripts. **Reference code not written** for them. Phase 10 has one script (`10-rotate-secret.sh`); pause and resume are commands in stage 10.1.

**Status:** written, not run. Nothing here has been executed.

## What you need first

- Azure CLI, logged in with `az login`, and the subscription you want. Check it with `az account show --query name -o tsv`.
- Docker Desktop (or Docker Engine) running. Script 05 uses it.
- `openssl` (for random secrets) and `curl`. Both come with macOS and WSL.
- `psql` (PostgreSQL client), used by script 07. On macOS: `brew install libpq`, then `brew link --force libpq`.
- The three shell variables for the LLM. Export them in your shell. Never write them into a file:
  `AZURE_API_KEY`, `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`.
- A budget alert in Cost Management, set before you create anything billable (phase 0 in `docs/PHASES.md`).

## The scripts, in order

| Script | Job |
|---|---|
| `01-env.sh` | Names and placeholders. Edit every `REPLACE-ME` value. Finds p15's `code/` folder (`APP_CODE_DIR`). Sourced by the other scripts |
| `02-resource-group-and-registry.sh` | Resource providers, resource group, Container Registry (Basic) |
| `03-postgres.sh` | Key Vault with secrets, then PostgreSQL Flexible Server and its database |
| `04-container-apps-env.sh` | Log Analytics workspace and the Container Apps environment |
| `05-build-and-push.sh` | Build the api and web images from p15's code and push them to the registry |
| `06-deploy-apps.sh` | Managed identity with two roles, then the api (internal) and web (public) container apps |
| `07-restart-test.sh` | Write a marker row with psql, restart the api, read the row back. Prints PASS or FAIL |
| `10-rotate-secret.sh` | Day 2 (extra). Rotate `inventory-api-key` or `azure-api-key` in Key Vault, restart the apps that read it, disable the old version |
| `99-teardown.sh` | Delete the resource group after you type its name |

`docker/Dockerfile.api` and `docker/Dockerfile.web` are used by script 05. Their build context is p15's `code/` folder. This project does not copy the app.

## Run it

```bash
cd excersices/Capstone-Practice/p17-inventory-deploy-by-hand      # or the reference folder
# 1. edit code/deploy/01-env.sh (replace every REPLACE-ME value)
bash code/deploy/02-resource-group-and-registry.sh
bash code/deploy/03-postgres.sh
bash code/deploy/04-container-apps-env.sh
bash code/deploy/05-build-and-push.sh
bash code/deploy/06-deploy-apps.sh
bash code/deploy/07-restart-test.sh
bash code/deploy/99-teardown.sh          # when you are finished
```

Each script checks the placeholders first (`require_set`) and stops with a message if one is left. p15's folder is found beside this project. To point somewhere else, `export APP_CODE_DIR=/path/to/p15-inventory-start-here/code` before you run script 05.

## Names and secrets

Names are in `01-env.sh`. Secret values never are. Key Vault holds `database-url`, `azure-api-key`, `inventory-api-key` and `pg-admin-password`. Container Apps read them through a managed identity. The troubleshooting table is in `docs/PHASES.md`.

No script puts a password on the command line, with one documented exception: `az postgres flexible-server create --admin-password` in script 03 (ADR-002, DESIGN section 12 item 7). The offline test `tests/test_scripts.py` checks that this is the only one.

## Files

- `.env.example`: a reminder of the shell variable names. It is not read by any script.
- `requirements.txt`: no Python packages. The tools are Azure CLI, Docker, `openssl` and `psql`.
- `tests/test_scripts.py`: offline checks on the scripts' text. Run with `pytest tests -q` from this folder (needs pytest). Nothing is executed on Azure.

## Fix pass (27 Nov 2026, read statically, nothing run)

One line per change:

- `01-env.sh`: `APP_CODE_DIR` is computed for both layouts (learner's `Capstone-Practice` copy first, reference copy second). Export `APP_CODE_DIR` to override.
- `05-build-and-push.sh`: stops with a message when `APP_CODE_DIR` has no `app/` folder, before any build.
- `03-postgres.sh`: `kv_set` writes the value to a 600-mode temporary file and uses `--file`, so no secret value is on the command line.
- `03-postgres.sh`: removed the `2>/dev/null` from `kv_set`, so the Key Vault error is shown on each failed attempt.
- `03-postgres.sh`: `database-url` now reaches Key Vault through `kv_set`, so the password is no longer on the command line (the old line 57 defect). The comment that cited "DESIGN D10" now cites DESIGN section 12.
- `03-postgres.sh`: the one remaining `--admin-password` flag (server create) is documented as a residual. The Azure CLI has no file or stdin option for it.
- `06-deploy-apps.sh`: the API has `--ingress internal`, so it has no public address (site page: "the backend accepts traffic only from the frontend"). The web app still has public ingress.
- `06-deploy-apps.sh`: the update branch also sets `AZURE_HAIKU_ENDPOINT` and `AZURE_HAIKU_MODEL_NAME`, so changing the model takes effect. An api created before this pass keeps its external ingress: delete it and re-run.
- `06-deploy-apps.sh`: the final echo no longer prints an API `/health` URL, which is unreachable from a laptop now.
- `07-restart-test.sh`: rewritten. Passwords go to `psql` through `PGPASSWORD` (the old `az postgres flexible-server execute --admin-password` line 20 is gone). The `az extension add rdbms-connect` line is gone with it.
- `07-restart-test.sh`: checks the active revision's `healthState` instead of `/health`, because the API is private. Sets `--min-replicas 1` for the test, and a trap sets it back to 0 on exit, including on FAIL.
- `07-restart-test.sh`: psql is checked before any step, with the install command in the message.
- `tests/test_scripts.py`: the old `password=` check flagged the current `PG_PASSWORD="$(az ...)"` line, so it could not pass. It now flags literal assignments only. New tests: the `--admin-password` residual, `--file` in `kv_set`, no `2>/dev/null`, internal API ingress, the update branch, the trap, and `APP_CODE_DIR`.
- `.env.example`: names `DATABASE_URL` (phase 9, read from Key Vault) and the optional `APP_CODE_DIR`.

## Closed in the 27 Nov open-items pass

Read statically, nothing run. Each line names the file and what changed.

- `06-deploy-apps.sh`: a new revision suffix on both update branches, so the same image tag (`v1` again) still rolls out. (Open-item list: "same-tag rollout unverified", now handled by the suffix. The `az` flag is in the verify list.)
- `06-deploy-apps.sh`: an api created before the ingress fix (external ingress) now stops the update with the fix command, instead of silently keeping its public address. Stage 6.2 has the check and the fix step.
- `07-restart-test.sh`: check 0a, the api must report `ingress.external` = `false` before the test starts.
- `07-restart-test.sh`: check 0b, the two api tables exist after startup (`products`, `stock_movements`).
- `07-restart-test.sh`: the active revision must be `Healthy` and `Running` (both fields), not only `Healthy`.
- `07-restart-test.sh`: replica names are recorded before the restart and must change after it. The restart is now proven, not assumed.
- `07-restart-test.sh`: the marker movement must appear exactly once, and the product row must still exist after the restart.
- `10-rotate-secret.sh` (new, day 2): rotates `inventory-api-key` (web and api restarted together) or `azure-api-key` (api only). The value comes from `openssl` or from `AZURE_API_KEY_NEW` in the shell. It goes through a 600-mode temporary file. Old version disabled after both apps are Healthy and Running.
- `tests/test_scripts.py`: nine numbered scripts; new tests for the revision suffix, the pre-fix stop, the replica and state checks, the single-row check, and the rotation script.
- `.env.example`: names `AZURE_API_KEY_NEW` for script 10.
- Open item 4 (restart test is a proxy) is narrowed: replica change plus both states plus the row count now back the restart. The row read-back is still the only proof of data.
- Open item 7 (re-running 06 re-creates role assignments) is still open. Not changed.

## Verify on first install

Run these in order. Each one needs the previous one to pass. Nothing here has been run.

1. `bash -c 'source code/deploy/01-env.sh && require_set && echo ok && echo "$APP_CODE_DIR"'` prints `ok` and a path ending in `p15-inventory-start-here/code`.
2. Script 03: `az keyvault secret list --vault-name "$KV_NAME" --query "[].name" -o tsv` lists four names. Check that a deliberately wrong secret name is not created.
3. Script 05: `az acr repository list --name "$ACR_NAME" -o tsv` lists both images.
4. Script 06: `az containerapp show --name "$API_APP" --resource-group "$RG_NAME" --query properties.configuration.ingress.external -o tsv` prints `false`.
5. Script 07 prints `PASS`, then `az containerapp show --name "$API_APP" --resource-group "$RG_NAME" --query properties.template.scale.minReplicas -o tsv` prints `0`.
6. Confirm the Azure CLI flags on the day with `az <command> --help`. The list is below, and each one is a check, not a guess:
   - `az keyvault secret set --file` (script 03 and 10)
   - `az keyvault secret set-attributes --id ... --enabled false` (script 10, step 5)
   - `az containerapp update --revision-suffix` (script 06 and script 10)
   - `az containerapp ingress enable --type internal --target-port 8000` (the fix step in stage 6.2, printed by 06)
   - `az containerapp replica list --name ... --resource-group ... --revision ... --query "[].name"` (script 07, check 3)
   - `az containerapp revision restart --revision` (script 07)
   - `az containerapp revision list` with `properties.runningState` as well as `healthState` (scripts 07 and 10)
   - `az containerapp logs show --type system` (phase 11 quick reference)
7. Script 07 prints `PASS:` with the replica check line. A FAIL with "the replica names did not change" means the restart never happened: read the revision and the system log.
8. Script 10 with `inventory-api-key` writes a new version, restarts both apps, and prints `Rotation complete`. Then the chat page still answers. Use the chat, not a `curl`, because the api is private.

## Open items

| # | Item | Where |
|---|---|---|
| 1 | Residual: `--admin-password` on server create (03). Fix: Entra-only auth, or ARM with a body file | DESIGN section 12 item 7 |
| 2 | The app connects as the PostgreSQL admin login | DESIGN section 12 item 5 |
| 3 | Private networking: the Azure-services firewall rule is still on. Design only | DESIGN section 12 item 2, phase 12 |
| 4 | The restart test checks revision state and replica names, still not the api's answer from inside. The row read-back is the proof | ADR-004 |
| 8 | Day-2 rotation of `database-url` is not scripted. Its password is `pg-admin-password`, and changing it needs `az postgres flexible-server update --admin-password`, which puts the value on the command line (same residual as item 1) | DESIGN section 12 item 9, stage 10.3 |
| 9 | Rotating `inventory-api-key` gives a short window of HTTP 401 (p15 answers a wrong key with 401) between the two restarts. Only the quiet-time rule is written, not a zero-downtime path | DESIGN section 9, stage 10.3 |
| 5 | Interrupting script 03 mid-write can leave the temporary file behind (`mktemp`, mode 600) | ADR-002 |
| 6 | The seed is not loaded by any script. Phase 9 loads it by hand | DESIGN section 12 item 6 |
| 7 | Re-running 06 re-creates role assignments. Not verified | `docs/STAGES.md` stage 6.1 |

## Review pass (26 Nov 2026, read statically, nothing run)

- "Nine scripts" corrected to eight in this README, DESIGN and ADR-001. The folder has eight numbered scripts. The nine count came from the nine phases, and phase 0 is not scripted.
- PHASES: phase names now carry their file names. Phase 8 is `99-teardown.sh`.
- ADR-002: only script 03 writes secret values to Key Vault. Script 06 refers to them.
- DESIGN section 8 and open items 5 and 6 added: the app uses the PostgreSQL admin login, and no script seeds Azure.
- `docker/Dockerfile.web`: the comment said the image has no database code. `COPY app/` copies it, though the UI never imports it. Comment corrected.
- Open: nothing run. The Azure CLI calls are read-checked only.

## Closed in the 28 Nov build pass

Run with pytest: 21 passed in `test_scripts.py` and `test_least_privilege.py` (the old suite plus four new least-privilege checks). Each line names the change and the test that would fail without it.

- **The api uses the least-privilege login** (owner decision, 28 Nov 2026; DESIGN section 12 item 5). Script 03 writes `inventory-app-db-password` and `inventory-retention-db-password` to Key Vault and builds `database-url` for `inventory_app`. Test: `test_least_privilege.py::test_api_connects_as_the_least_privilege_login`.
- **Script 09 creates the roles** from p15's `scripts/least_privilege.sql`, read through `APP_CODE_DIR` (not copied). Passwords go to psql on stdin, never on the command line. It stops if the seed tables are missing. Tests: `test_least_privilege_script_reads_p15_sql_and_hides_passwords`, `test_least_privilege_script_checks_the_tables_before_granting`, `test_no_copy_of_the_p15_sql_lives_in_this_project`. The numbered-script test now expects ten scripts, including 09.
- **Seed uses the admin login** (stage 9.1 uses `SEED_DATABASE_URL` built from `pg-admin-password`). Stage 9.1b is the new stage for script 09.
- **Script 07 no longer expects the api to create tables** (p15 changed this on 27 Nov). It checks the tables and stops with a message until the seed has run.
- **Script 10 comments** now name `inventory-app-db-password` as the `database-url` password.

## Still open after the 28 Nov build pass

- Script 07 and the seed use the admin login on purpose. The app role cannot write `stock_movements` (DESIGN section 12 item 5).
- Phase order: script 07 (phase 7) needs the seed (phase 9). A learner decision is needed on moving the seed earlier (DESIGN section 12 item 6).
- Rotating `inventory-app-db-password` is not scripted (DESIGN section 12 item 9).
- Nothing has been run against Azure. The offline suite and the static checks are the only evidence.
