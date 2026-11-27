# Automate it (p18): code

Two GitHub Actions workflows. `deploy.yml` redeploys the inventory agent on every push to `main` that changes app code, and can be started by hand. `destroy.yml` deletes the resource group when you start it by hand and type `destroy`, and can also delete the Entra app registration. Azure login uses OIDC, so no Azure password is stored in GitHub.

**Status:** written, not run. Fix pass of 27 Nov 2026 (read statically; nothing run).

## Important: copy the .github folder to the repo root

GitHub reads workflows only from `<repo root>/.github/workflows/`. The files here are under `code/.github/` so they are kept with this project. To run them, copy the folder:

```bash
# from the repository root
mkdir -p .github/workflows
cp <path to p18>/code/.github/workflows/*.yml .github/workflows/
```

The workflows build images from two other projects. Their folder names are in the workflow files, and the folder that holds them comes from the `CAPSTONE_ROOT` variable:
- app code: `<CAPSTONE_ROOT>/p15-inventory-start-here/code`
- Dockerfiles: `<CAPSTONE_ROOT>/p17-inventory-deploy-by-hand/code/deploy/docker`

`CAPSTONE_ROOT` is the folder, from the repo root, that contains those project folders. The workflow files do not contain that path. If you move the folders, change only the variable. The trigger paths in `deploy.yml` (`on.push.paths`) do name `p15` and `p17` folders, because GitHub reads trigger paths before it can read variables. Change them too if you rename those folders.

## Setup order

1. Run p17 scripts 01 to 06 first. The apps must exist, because this pipeline updates them and does not create them (ADR-003).
2. Create an Entra app registration with a federated credential for the `main` branch. Subject: `repo:OWNER/REPO:ref:refs/heads/main`. Issuer: `https://token.actions.githubusercontent.com`. Audience: `api://AzureADTokenExchange`. Replace `OWNER/REPO` with your GitHub owner and repository name. Record the client ID, the object ID and the tenant ID in your notes, not in a file in the repo.
3. Give that app's service principal `Contributor` on the resource group and `AcrPush` on the registry.
4. In GitHub, add the secrets and variables below.
5. Push a change under the app folders to `main`, or run `deploy-inventory` from the Actions tab.

## GitHub settings (names only)

| Kind | Name | Used for |
|---|---|---|
| Secret | `AZURE_CLIENT_ID` | App registration client ID (not a password). Also used by destroy's identity step |
| Secret | `AZURE_TENANT_ID` | Entra tenant ID |
| Secret | `AZURE_SUBSCRIPTION_ID` | Subscription ID |
| Variable | `CAPSTONE_ROOT` | Folder, from the repo root, that holds the p15 and p17 folders |
| Variable | `AZ_RESOURCE_GROUP` | Resource group from p17 `01-env.sh` |
| Variable | `ACR_NAME` | Registry name from p17 `01-env.sh` |
| Variable | `API_APP_NAME` | API container app name (`API_APP`) |
| Variable | `WEB_APP_NAME` | Web container app name (`WEB_APP`) |

The pre-flight step of `deploy.yml` checks all eight names before it logs in. It prints the name of a missing one, never a value.

Values are never written in any file. `tests/test_workflows.py` checks that no GUID appears in the workflow files.

## Permissions needed for the identity cleanup

`destroy.yml` can delete the app registration, its service principal and its federated credential when `delete_identity` is ticked. The identity that runs destroy is the app itself. Deleting an app registration needs a Microsoft Graph directory permission (for example `Application.ReadWrite.OwnedBy`) with admin consent. Check this in your tenant before you rely on the automated step. If it is not granted, the identity step fails with an authorization error, and you delete the identity by hand (below).

## Manual identity cleanup (fallback, from your laptop)

Run this after the destroy workflow, or instead of its identity step. Sign in with `az login` to the same tenant and subscription.

```bash
APP_ID="<client ID from your notes>"
OBJECT_ID="$(az ad app show --id "$APP_ID" --query id -o tsv)"
az role assignment list --assignee "$APP_ID" -o table                  # note the roles, then remove them
az role assignment delete --assignee "$APP_ID"                         # removes Contributor and AcrPush
for CRED in $(az ad app federated-credential list --id "$OBJECT_ID" --query "[].name" -o tsv); do
  az ad app federated-credential delete --id "$OBJECT_ID" --federated-credential-id "$CRED"
done
az ad sp delete --id "$APP_ID"
az ad app delete --id "$OBJECT_ID"
```

**Verify list (each should print nothing, or "does not exist"):**
- `az ad app show --id "$APP_ID"` gives an error that the app does not exist.
- `az ad sp show --id "$APP_ID"` gives an error that the service principal does not exist.
- `az role assignment list --assignee "$APP_ID" -o table` prints an empty table.
- `az group exists --name "$AZ_RESOURCE_GROUP"` prints `false`.
- Deleted apps stay in Entra's recycle bin for 30 days. They are inactive. Purge them only if you need the name.

## Offline tests

```bash
cd code
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
```

The tests parse the YAML and check the required keys. They do not call Azure or GitHub. A test skips when its workflow file is missing, so the file runs phase by phase. When every phase is done, the run reports 18 passed.

## What each workflow does

- `deploy.yml`: runs on a push to `main` that changes the app folders or the workflow, or on a manual run. It checks out the code, checks the settings and folders, logs in with OIDC, builds and pushes both images tagged with the commit SHA, points each container app at its new image, smoke-tests the web page and `/health` (20 attempts, 15 seconds apart, each), writes a summary, and on a failure prints the diagnostics.
- `destroy.yml`: checks the typed word first, then logs in, then deletes the resource group (up to 3 attempts, 60 seconds apart), then deletes the Entra identity if `delete_identity` is ticked, then prints a verification list in the run summary. A wrong word stops the run before any login.

## Fix pass (27 Nov 2026, read statically, nothing run)

- `deploy.yml` `on.push.paths` (lines 10-15): a push that changes only docs does not start a run. Closes the audit bug for deploy.
- `deploy.yml` `on.workflow_dispatch` (line 16): Run workflow button.
- `deploy.yml` pre-flight step "Check repository configuration" (lines 43-69): names the missing secret or variable, checks both folders, runs before login.
- `deploy.yml` `CAPSTONE_ROOT` (line 27) and `APP_CONTEXT`, `DOCKER_DIR` (lines 32-33): the project folder comes from a variable, not from the file.
- `deploy.yml` smoke step (lines 99-120): web page and `/health`, both with the same retry loop.
- `deploy.yml` summary (lines 122-131) and diagnostics on failure (lines 133-155).
- `destroy.yml` `delete_identity` input (lines 13-17): opt-in, default off.
- `destroy.yml` group delete with 3 attempts (lines 51-66), and the identity step in the order credential, service principal, app (lines 68-82). Closes the audit bug for destroy.
- `destroy.yml` verification list (lines 84-101).
- `tests/test_workflows.py`: 18 cases from 15 functions. New tests: smoke test of both URLs, paths filter, workflow_dispatch, pre-flight before login, diagnostics on failure, no hard-coded project folder (both files), identity step after the group delete and opt-in. Missing files skip, so the file runs phase by phase.
- `.env.example`: `CAPSTONE_ROOT` added. Names only.
- ADR-002 (Azure instead of AWS) and ADR-003 (update the image, not the stack) written. The site's AWS-only steps are listed as out of scope in `docs/DESIGN.md`.

## Verify on first install

1. The file has 18 cases. The phase subsets in `docs/STAGES.md` (stages 3.2, 4.3 and 5.3) give 10, 17 and 18 passed, using `pytest -k`. Read any skip message: it names the file that is missing.
2. `az ad app federated-credential list --help` and `az ad app federated-credential delete --help`: confirm `--id` takes the object ID, and `--federated-credential-id` takes the credential name. Destroy uses both.
3. `az containerapp logs show --help`: confirm `--tail`. `az acr repository show-tags --help`: confirm `--orderby`.
4. `az containerapp show --name "$API_APP" --resource-group "$AZ_RESOURCE_GROUP" --query properties.configuration.activeRevisionsMode`: the revision mode decides whether a failed update keeps the old revision serving (DESIGN section 9, ADR-003).
5. Check the Graph permission (above) on a throwaway app before you tick `delete_identity` on the real one.
6. Optional: `actionlint` on both files (DESIGN section 9 lists it as an extra). Not run.

## Remaining open items

- Nothing in this folder has been run. Live runs, the throwaway destroy and the three timed deploys are phases 4, 5 and 8.
- Identity split (DESIGN open question 1). The deploy and destroy workflows still share one identity.
- Test job before deploy (open question 3, phase 7.1). Actions are not pinned to commit SHAs (open question 4, phase 7.1).
- Environment reviewer (open question 2, phase 7.2). The destroy workflow has no reviewer.
- Azure cost figures in DESIGN section 11 come from the pricing pages named there. Verify them on the day.
- Phase 7.3 (announcement) needs a webhook secret that the learner creates. No webhook is set up here.

## Review pass (26 Nov 2026, read statically, nothing run)

- `tests/test_workflows.py`: `triggers()` accepts the `on` key and the boolean `True` key that PyYAML produces. Checked by reading.
- Both workflow files were read as YAML 1.1 by hand: indentation, quoting of `${{ }}` plain scalars, `run: |` blocks, and booleans (`true`, `false`). No parse error found. Not parsed by a tool.
- No GUID appears in any workflow file.
- PHASES: the `KeyError: 'on'` troubleshooting row applies only to a new test.
