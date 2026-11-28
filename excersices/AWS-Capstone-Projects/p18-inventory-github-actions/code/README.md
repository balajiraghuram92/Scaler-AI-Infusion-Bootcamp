# Automate it (p18): code

Two GitHub Actions workflows. `deploy.yml` redeploys the inventory agent on every push to `main` that changes app code, and can be started by hand. `destroy.yml` deletes the resource group when you start it by hand and type `destroy`, and deletes the Entra app registration too, unless you tick `keep_entra_app`. Azure login uses OIDC, so no Azure password is stored in GitHub.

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
2b. **Needed once the `production` environment is in the workflows** (both `deploy.yml` and `destroy.yml` name it). A job that names an environment gets the OIDC subject `repo:OWNER/REPO:environment:production`, not the `main` subject above, so without this second credential the login fails with "No matching federated identity record found". In the app registration, add a second federated credential: Subject `repo:OWNER/REPO:environment:production`, same issuer and audience. Then, in GitHub, Settings > Environments > New environment named `production`, tick "Required reviewers" and add yourself. A run then waits at the deploy job until you approve it. To skip the reviewer for a while, delete the `environment:` lines in both files; the test job still runs first.
3. Give that app's service principal `Contributor` on the resource group and `AcrPush` on the registry.
4. In GitHub, add the secrets and variables below.
5. Push a change under the app folders to `main`, or run `deploy-inventory` from the Actions tab. The `test` job runs first. A failing test in p15 stops the run before any Azure login.
6. Optional (phase 7.3): create the chat webhook and add it as the `DEPLOY_WEBHOOK_URL` secret (section "Announcement webhook" below).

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
| Secret (optional) | `DEPLOY_WEBHOOK_URL` | Chat incoming-webhook URL. When empty, the announcement step skips itself |

The pre-flight step of `deploy.yml` checks all eight names before it logs in. It prints the name of a missing one, never a value.

Values are never written in any file. `tests/test_workflows.py` checks that no GUID appears in the workflow files.

## Permissions needed for the identity cleanup

`destroy.yml` deletes the app registration, its service principal and its federated credential by default. Tick `keep_entra_app` to keep them. The `az ad app delete`, `az ad sp delete` and `az ad app federated-credential delete` calls go to Microsoft Graph, and the app that signs in to run them is the same app being deleted.

- **Permission:** Graph application permission `Application.ReadWrite.All`, with admin consent. `Application.ReadWrite.OwnedBy` works only when the signing app is listed as an owner of the app it deletes. A new app registration does not list itself as an owner, so for the course use `Application.ReadWrite.All`, or add the app as an owner of itself and use `OwnedBy`. Both are broad. This is open question 7 in DESIGN.
- **Where to grant it:** Entra admin center > App registrations > your app > API permissions > Add a permission > Microsoft Graph > Application permissions. Then Grant admin consent. You need an admin role in the tenant.
- **How to check it (read-only, before you run destroy with the identity deleted):**
  ```bash
  APP_ID="<client ID from your notes>"
  OBJECT_ID="$(az ad app show --id "$APP_ID" --query id -o tsv)"
  az ad app permission list --id "$APP_ID" -o table          # the Graph permissions the app asks for
  az ad app permission list-grants --id "$APP_ID" -o table   # the permissions that have admin consent
  az ad app owner list --id "$OBJECT_ID" -o table            # is the app an owner of itself?
  ```
  Each `list` command is read-only. The flags were not checked on the day: run `az ad app permission list --help` first.
- **Throwaway test (the only sure check):** create a throwaway app, add a federated credential, then run `destroy-inventory` on it (the default deletes the identity), or run the manual fallback below on it. If the app is gone and no `Authorization_RequestDenied` appears, the permission works. Do this on a throwaway app before the real one.
- If the permission is missing, the identity step fails with `Authorization_RequestDenied` or "Insufficient privileges". The group delete has already run, so nothing is lost. Delete the identity by hand (below).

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

## Announcement webhook (phase 7.3)

The deploy workflow posts one line to a chat channel after a green deploy, when `DEPLOY_WEBHOOK_URL` is set. Creating the webhook is a manual step, and only you can do it.

- **Slack:** open api.slack.com/apps, Create New App, From scratch. Under Features, Incoming Webhooks, switch it on, then Add New Webhook to Workspace and pick the channel. Copy the URL that starts with `https://hooks.slack.com/services/`. Store it as the `DEPLOY_WEBHOOK_URL` secret (Settings > Secrets and variables > Actions > New repository secret).
- **Microsoft Teams:** the old "Incoming Webhook" connector is being retired. Use a Workflows flow instead (the "Post to a channel when a webhook request is received" template). Copy its HTTP POST URL into the secret. Teams Workflows expects an Adaptive Card payload, so the `jq -n --arg text` line in `deploy.yml` needs changing before it works. Check the current Teams template on the day.
- Treat the URL like a password. Anyone with it can post to the channel. Never paste it into a file, a commit or a chat.
- **Test it:** after the secret is saved, run `deploy-inventory` from the Actions tab. The announcement step prints `Announcement sent.` in its log, and the message appears in the channel. If the step prints `No DEPLOY_WEBHOOK_URL secret`, the secret name is wrong.
- Not verified: the exact screens of the Slack and Teams pages change often. Follow the current menu names on the day.

## Offline tests

```bash
cd code
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest
```

The tests parse the YAML and check the required keys. They do not call Azure or GitHub. A test skips when its workflow file is missing, so the file runs phase by phase. When every phase is done, the run reports 22 passed (19 functions; the 27 Nov pass added four, for the test job, the environment, and the announcement).

## What each workflow does

- `deploy.yml` job `test`: checks out the code, installs p15's `requirements.txt` and `requirements-dev.txt` on Python 3.12, and runs `pytest -q` in p15's folder. No Azure login.
- `deploy.yml` job `deploy` (needs `test`, environment `production`): runs on a push to `main` that changes the app folders or the workflow, or on a manual run. It checks the settings and folders, logs in with OIDC, builds and pushes both images tagged with the commit SHA, points each container app at its new image, smoke-tests the web page (20 attempts, 15 seconds apart), checks that the API's new revision is Provisioned and that the API has no public address, writes a summary, posts the announcement if `DEPLOY_WEBHOOK_URL` is set, and on a failure prints the diagnostics.
- `destroy.yml` (environment `production`): checks the typed word first, then logs in, then deletes the resource group (up to 3 attempts, 60 seconds apart), then deletes the Entra identity unless `keep_entra_app` is ticked, then prints a verification list in the run summary. A wrong word stops the run before any login.

## Why the API is not smoke-tested over HTTP

p17's API has internal ingress (ADR-004). A GitHub runner cannot reach it, so the 27 Nov pass removed the `/health` check from the deploy job. Its replacement checks the revision: `provisioningState` is `Provisioned`. A revision scaled to zero reports no health state, so a health check would fail on an idle app. The health proof stays in p17 stages 7.2 and 9.2.

## Fix pass (27 Nov 2026, read statically, nothing run)

- `deploy.yml` `on.push.paths` (lines 10-15): a push that changes only docs does not start a run. Closes the audit bug for deploy.
- `deploy.yml` `on.workflow_dispatch` (line 16): Run workflow button.
- `deploy.yml` pre-flight step "Check repository configuration" (lines 43-69): names the missing secret or variable, checks both folders, runs before login.
- `deploy.yml` `CAPSTONE_ROOT` (line 27) and `APP_CONTEXT`, `DOCKER_DIR` (lines 32-33): the project folder comes from a variable, not from the file.
- `deploy.yml` smoke step (lines 99-120 at the time): web page and `/health`, both with the same retry loop. Superseded in the 27 Nov open-items pass: `/health` is no longer called (the API is private).
- `deploy.yml` summary (lines 122-131) and diagnostics on failure (lines 133-155).
- `destroy.yml` `keep_entra_app` input (lines 14-18): default off, so the identity is deleted unless you tick it. Changed 28 Nov from the opt-in `delete_identity`.
- `destroy.yml` group delete with 3 attempts (lines 53-67), and the identity step in the order credential, service principal, app (lines 70-96), skipped when `keep_entra_app` is ticked. Closes the audit bug for destroy.
- `destroy.yml` verification list (lines 98 to the end).
- `tests/test_workflows.py`: 18 cases from 15 functions. New tests: smoke test of both URLs, paths filter, workflow_dispatch, pre-flight before login, diagnostics on failure, no hard-coded project folder (both files), identity step after the group delete and opt-in. Missing files skip, so the file runs phase by phase.
- `.env.example`: `CAPSTONE_ROOT` added. Names only.
- ADR-002 (Azure instead of AWS) and ADR-003 (update the image, not the stack) written. The site's AWS-only steps are listed as out of scope in `docs/DESIGN.md`.

## Closed in the 27 Nov open-items pass

Read statically, nothing run. Each line names the file and what changed.

- `deploy.yml` job `test` (new): p15's offline tests run before `deploy`, and `deploy` has `needs: test`. Open question 3 closed in the files; the failing-test exercise (stage 7.1) is still to run.
- `deploy.yml` `environment: production` (new, on `deploy` and `destroy`): the reviewer gate. Needs the environment and the second federated credential (setup 2b). Open question 2 closed in the files; the reviewer setup is still manual.
- `deploy.yml` smoke test: the API `/health` check is removed, because the API is private. The API check reads `provisioningState` and the external-ingress flag. The old check would have failed on every run.
- `deploy.yml` announcement (new, optional): posts to `DEPLOY_WEBHOOK_URL` after a green run; skips when the secret is empty. Webhook creation steps are in the section above.
- `deploy.yml` SHA pinning: a note at the top says how to pin each `uses:` line to a full commit SHA. The tags are kept. The SHAs are not written, because they cannot be checked offline. Open question 4 is guidance only.
- `destroy.yml`: the identity step has a comment that names the Graph permission and points to the check. The section "Permissions needed for the identity cleanup" now has the permission, where to grant it, and the read-only check commands.
- `destroy.yml` `environment: production` (new): same reviewer gate as deploy.
- `tests/test_workflows.py`: four new functions (test job before deploy, environment on both workflows, test job installs p15's test requirements and never logs in, announcement reads an optional secret). The smoke-test function now asserts no `/health`.
- `.env.example`: `DEPLOY_WEBHOOK_URL` named as optional.
- Cost figures (DESIGN section 11) are now marked as estimates with formulas.

## Verify on first install

1. The file has 22 cases. The phase subsets in `docs/STAGES.md` give the counts for each phase, using `pytest -k`. Read any skip message: it names the file that is missing. Before the phase 7 functions exist, the count is 18.
2. `az ad app federated-credential list --help` and `az ad app federated-credential delete --help`: confirm `--id` takes the object ID, and `--federated-credential-id` takes the credential name. Destroy uses both.
3. `az containerapp logs show --help`: confirm `--tail`. `az acr repository show-tags --help`: confirm `--orderby`.
4. `az containerapp show --name "$API_APP" --resource-group "$AZ_RESOURCE_GROUP" --query properties.configuration.activeRevisionsMode`: the revision mode decides whether a failed update keeps the old revision serving (DESIGN section 9, ADR-003).
5. Check the Graph permission (section "Permissions needed for the identity cleanup") on a throwaway app before you run destroy on the real one with the identity deleted. Run the three read-only commands there first.
6. Optional: `actionlint` on both files (DESIGN section 9 lists it as an extra). Not run.
7. Flags added in the 27 Nov pass, each to check with `--help` before the first run: `az ad app permission list`, `az ad app permission list-grants`, `az ad app owner list`, `az containerapp revision list --query` with `properties.provisioningState`, and `az containerapp show ... ingress.external`.
8. Tools on the runner, not checked: `jq` (preinstalled on `ubuntu-latest`, used by the announcement step), `actions/setup-python@v5` with `"3.12"`, and p15's `requirements-dev.txt` installing cleanly and `pytest -q` passing offline. If p15's tests need Azure or a database, the test job fails. Fix that in p15 or mark the tests, and do not delete the job.

## Remaining open items

- Nothing in this folder has been run. Live runs, the throwaway destroy and the three timed deploys are phases 4, 5 and 8.
- Identity split (DESIGN open question 1). The deploy and destroy workflows still share one identity, so the deploy identity keeps the destroy's broad Graph permission if it is granted.
- Actions are not pinned to commit SHAs (open question 4). The note at the top of `deploy.yml` says how. The SHAs are for the learner to copy on the day.
- Environment reviewer is in the files (open question 2), but the reviewer and the second federated credential are set up by hand. Until they are, `deploy` and `destroy` fail at login (setup 2b).
- Azure and GitHub cost figures in DESIGN section 11 are estimates with a formula. Verify the rates on the day.
- The announcement needs a webhook URL that the learner creates (section "Announcement webhook"). No webhook is set up here, and the Teams payload is not switched.

## Review pass (26 Nov 2026, read statically, nothing run)

- `tests/test_workflows.py`: `triggers()` accepts the `on` key and the boolean `True` key that PyYAML produces. Checked by reading.
- Both workflow files were read as YAML 1.1 by hand: indentation, quoting of `${{ }}` plain scalars, `run: |` blocks, and booleans (`true`, `false`). No parse error found. Not parsed by a tool.
- No GUID appears in any workflow file.
- PHASES: the `KeyError: 'on'` troubleshooting row applies only to a new test.
