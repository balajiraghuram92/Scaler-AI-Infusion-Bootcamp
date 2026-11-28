# p18: Automate it, push code and get a deployment (system design)

**Status:** designed and written, not run. Course: "Automate it: push code, get a deployment" (CI and CD, GitHub OIDC to the cloud). Cloud: Azure, per `../../../../TRIP_BUDDY_HANDOFF.md` and ADR-002. Workflows: [`code/.github/workflows/`](../code/.github/workflows/).
**Architecture:** the app is p15's. The platform is p17's. Read those DESIGNs first. This document covers only the pipeline and the trust between GitHub and Azure.
**Fix pass:** 27 Nov 2026. Scope table added, paths filter, `workflow_dispatch`, pre-flight check, web smoke test, diagnostics, summary, Entra identity cleanup on destroy, cost figures, ADR-002 and ADR-003.

## Scope from the site page

Source: the course page `AWS-Capstone/inventory-aws-github-actions/` on the learner's site. Each row is one deliverable, lab, check or exercise from that page. Status: **Covered** (already in this project), **Added** (this pass), **Out of scope** (with the reason).

| # | Site deliverable | Where we cover it | Status |
|---|---|---|---|
| R1 | Push to main starts a deploy | `deploy.yml` `on.push`, Phase 4.1 | Covered |
| R2 | Only app changes deploy (paths filter) | `deploy.yml` `on.push.paths`, Phase 4.1, `test_deploy_has_a_paths_filter_for_app_changes` | Added |
| R3 | Run workflow button on the deploy (`workflow_dispatch`) | `deploy.yml` `on.workflow_dispatch`, Phase 4.1, `test_deploy_has_workflow_dispatch` | Added |
| R4 | Manual destroy with a typed confirm | `destroy.yml` `confirm` input, Phase 5.1 (word is `destroy`, F5; the site's word is DELETE, same catch) | Covered |
| R5 | Delete-everything also removes shared identity (site's `delete_shared`) | `destroy.yml` `keep_entra_app` input (default off, so the identity is deleted), Phase 5.3. Maps to the Entra identity because ACR and Key Vault go with the group | Added (default changed 28 Nov: deleted unless kept) |
| R6 | Stop early when a setting is missing | "Check repository configuration" step, Phase 4.1, `test_deploy_checks_configuration_before_login` | Added |
| R7 | No cloud password stored in GitHub (OIDC) | ADR-001, Phase 1.1 | Covered |
| R8 | Trust rule matches one repository and one branch | Federated credential subject `ref:refs/heads/main` only, Phase 1.1 | Covered |
| R9 | Token claims: issuer, audience, subject, expiry | DESIGN section 8, Phase 1.1 concept questions | Covered |
| R10 | Repository name must match exactly (case) | Troubleshooting row, `docs/PHASES.md` | Covered |
| R11 | Least privilege role (site starts with AdministratorAccess, narrowing is an exercise) | `Contributor` on the group and `AcrPush` on the registry from the start, Phase 1.2 | Covered |
| R12 | Minimal `permissions:` at the top | `deploy.yml`, `destroy.yml` | Covered |
| R13 | One deploy at a time, never cancelled | `concurrency` in both files, Phase 4.1 | Covered |
| R14 | Settings with defaults: region, version, model | Out of scope: region and app settings belong to p17's platform config. The pipeline sets only the image (ADR-003) | Out of scope |
| R15 | Checkout the commit | `actions/checkout@v4`, Phase 4.1 | Covered |
| R16 | Registry login and create repositories if missing | Out of scope: `az acr login` is used. ACR creates a repository on first push, and the registry belongs to p17 | Out of scope |
| R17 | Copy app secrets to a secret store on every run (SSM) | Out of scope: p17 keeps app secrets in Key Vault. The pipeline never copies secret values (D6, ADR-002) | Out of scope |
| R18 | Build and push both images | Phase 4.2 | Covered |
| R19 | Tag images with the commit ID | `$GITHUB_SHA` tag, Phase 4.2 (D3) | Covered |
| R20 | Also tag with a version name (v1) | Out of scope: a moving tag is the problem D3 rejects. Revisions carry the version | Out of scope |
| R21 | Update the running app to the new image | `az containerapp update --image`, Phase 4.2 (ADR-003) | Covered |
| R22 | Safe first creation, with cleanup of a failed first create | Out of scope: the pipeline never creates the platform. p17 scripts do (ADR-003) | Out of scope |
| R23 | Rolling update that keeps the old version when the new one fails | Container Apps revisions. Rollback in Phase 6.2. Check the revision mode in p17 | Covered |
| R24 | Smoke test the web page: HTTP 200 for up to 5 minutes | `deploy.yml` smoke step, Phase 4.3, `test_deploy_smoke_tests_the_web_page_and_checks_the_api_revision` | Added |
| R25 | Smoke test the API (`/health`) | Not over HTTP, because the API is private. The step checks that the API revision is `Provisioned` with no public address (`deploy.yml:147-167`, Phase 4.3). Health is proven in p17 stages 7.2 and 9.2 | Covered (changed) |
| R26 | Summary box with the URL, commit and image names | `deploy.yml` summary step (`:169-178`), Phase 4.3. Region and model are not written, because the pipeline sets neither (R14) | Added (changed) |
| R27 | Diagnostics on failure: events, task stop reasons, last log lines | `deploy.yml` diagnostics step (`failure()`), Phase 4.3, `test_deploy_diagnostics_runs_only_on_failure` | Added |
| R28 | Troubleshooting table | `docs/PHASES.md` troubleshooting, extended for Azure | Covered |
| R29 | Destroy retries three times, a minute apart | `destroy.yml` delete step, Phase 5.2 | Added |
| R30 | Verification list after destroy (empty means gone) | `destroy.yml` verify step, Phase 5.3 | Added |
| R31 | Teardown order: deployment first, identity last | `destroy.yml` order, Phase 5.3, `test_destroy_deletes_the_entra_identity_after_the_group_by_default_and_keep_flag_opts_out` | Covered |
| R32 | Put the code in a repository and copy the workflows to the root | `code/README.md`, Phase 0.2 | Covered |
| R33 | Create the trust role with a stack deploy from the laptop | Phase 1.1 with `az ad` commands (ADR-002) | Covered |
| R34 | Stack flags: CAPABILITY_NAMED_IAM, CreateOidcProvider=false | Out of scope: CloudFormation and IAM only. The Azure case (app with the same name exists) is a troubleshooting row | Out of scope |
| R35 | Variables and secrets in GitHub | Phase 2.1 and 2.2 (five variables, three secrets) | Covered |
| R36 | First automated deployment, then a real change ships | Phase 4.2 verify | Covered |
| R37 | Day-2: ship a change, undo a bad change | Phase 6.1 and 6.2 | Covered |
| R38 | Day-2: switch the model, rotate the key | Out of scope: model and key belong to p15 and p17 (Key Vault rotation is p17's day-2) | Out of scope |
| R39 | Day-2: run v2 beside v1 | Out of scope: one app pair per environment. Revisions cover rollback | Out of scope |
| R40 | Day-2: pause overnight | Out of scope: scale settings are p17 config, and this pipeline does not change them (ADR-003) | Out of scope |
| R41 | Day-2: read logs | Diagnostics (R27), Phase 6.2 | Covered |
| R42 | Exercise: unit tests gate the deploy | Phase 7.1 | Covered |
| R43 | Exercise: only main can deploy | Subject is `main` only from Phase 1.1 | Covered |
| R44 | Exercise: a human approves each deploy | Phase 7.2 (environment `production`) | Covered |
| R45 | Exercise: narrow the role | Phase 1.2 (`Contributor` on the group, `AcrPush` on the registry) | Covered |
| R46 | Exercise: announce each deploy to chat | Phase 7.3 | Added |
| R47 | "Check your understanding" questions | Phase-end questions in `docs/STAGES.md` | Covered |
| R48 | Cost figures (prices checked Nov 2026) | Section 11 below (Azure figures to verify on the day) | Added |
| R49 | Runner minutes on the free plan | Section 11, troubleshooting row | Added |
| R50 | Timing: about 40 minutes; 10 to 12 minutes first deploy, about 5 after | `docs/PHASES.md` time column, target in N1 | Covered |
| R51 | Vocabulary: workflow, trigger, runner, job, step, variables, secrets | Phase 0.1 | Covered |
| R52 | Check before the first push: `git status` must not list `.env` (site Part 3, piece A) | Not in `docs/STAGES.md` yet. Gap: add it to stage 0.2 | Gap (open) |

**Count:** 52 rows. Covered 30, added 12, out of scope 9, gap 1 (R52, open). Every out-of-scope row has a reason and, where a swap is involved, an ADR (ADR-002 for Azure, ADR-003 for the image update).

## 1. Problem framing

Every change to the inventory agent should reach the live URL without anyone logging in to Azure by hand. Tearing the environment down should be one deliberate action, not something that happens by accident. A change to the docs or the tests should not redeploy the app.

**CI and CD in plain words.** Continuous integration (CI) checks each change automatically: it builds, runs tests and reports the result. Continuous delivery (CD) takes a passing build and puts it in an environment without a manual copy step. This pipeline does the CD part: build two images, push them, point the apps at them, and check the result. Its first CI piece is the smoke test that loads the live web page and the API. The offline workflow tests run on your machine with `pytest` in `code/`. No job runs them yet. Adding them as a gate is phase 7 (open question 3).

Who asks: the learner, who will own the pipeline the way a team would.

## 2. Requirements

**Functional**
- F1. A push to `main` that changes app code builds and deploys both images. A push that changes only docs does not start the deploy.
- F2. Azure login uses OIDC. No Azure password or client secret is stored in GitHub.
- F3. Images are tagged with the commit SHA, so every deploy traces to one commit.
- F4. A smoke test calls the web page (`GET /`) and checks the API revision after the update. The page gets 20 attempts, 15 seconds apart, and must return HTTP 200. The API revision must read `Provisioned` within 20 attempts, 15 seconds apart. The runner never calls the API over HTTP (section 8). Typically about 5 minutes. Worst case about 8 minutes, when every request runs into its 10-second timeout.
- F5. Destroy is manual (`workflow_dispatch`) and needs the typed word `destroy`. The check runs before any login.
- F6. Workflow files are checked offline by pytest: triggers, the paths filter, `workflow_dispatch`, OIDC permission, secret names, the pre-flight check, the diagnostics step, the confirm input, the destroy order, and no GUIDs or hard-coded project folder.
- F7. A missing repository secret or variable stops the deploy before any Azure call, and the message names the missing setting but never prints a value.
- F8. A failed deploy prints the evidence (image tags, revisions, replicas, last 80 log lines) in its log, without a person running commands.
- F9. Destroy also deletes the Entra app registration, its service principal and its federated credential, in that order, unless `keep_entra_app` is ticked. The run ends with a verification list.

**Non-functional**
- N1. Deploy takes under 10 minutes from push to a passing smoke test (measure over three runs).
- N2. No long-lived Azure credential in GitHub (OIDC only).
- N3. Deploys do not overlap, and a deploy is never cancelled part way through (concurrency group).
- N4. Least permissions: the workflow asks for `contents: read` and `id-token: write`, and nothing else.
- N5. Traceability: image tag equals commit SHA. The revision in Container Apps is one deploy.
- N6. Recovery: a bad deploy is rolled back by a revert commit, or by activating the previous revision in Azure.
- N7. The project folder is never written into the workflow files. It comes from the `CAPSTONE_ROOT` repository variable. Only the trigger paths name the project folders, because `on.paths` cannot read variables.

## 3. What we reuse from Trip Buddy

| Trip Buddy part | Here | Status |
|---|---|---|
| Azure path with managed identity and Key Vault | Used through p17. The pipeline uses OIDC instead of a stored secret | changed |
| Offline pytest rule | Applied to the YAML files with PyYAML | reused |
| Docker image per container app | Built in the pipeline, pushed to ACR | reused |
| CI workflow | Not in Trip Buddy yet | new here |

### Course (AWS) to Azure mapping

| Course part (AWS) | Here (Azure) | Where |
|---|---|---|
| GitHub OIDC to an AWS role | GitHub OIDC to an Entra ID federated credential | `azure/login@v2`, ADR-001, ADR-002 |
| AWS CLI in the pipeline | Azure CLI in the pipeline | `deploy.yml`, `destroy.yml` |
| Image push to ECR | Image push to ACR | `deploy.yml` |
| CloudFormation stack update | `az containerapp update --image` | `deploy.yml`, ADR-003 |
| Load balancer health check | `curl` smoke test on the web page, and a revision check for the private API | `deploy.yml` |
| Stack delete | `az group delete` after a typed confirm, then the Entra identity | `destroy.yml` |
| SSM copy of secrets | Not done. p17 keeps secrets in Key Vault | ADR-002 |

## 4. Decisions and trade-offs

| # | Decision | Alternatives | Chosen | Why |
|---|---|---|---|---|
| D1 | Azure login | Client secret in GitHub | OIDC federated credential. ADR-001 | No stored password |
| D2 | Trigger | Manual deploy, or a tag | Push to `main` that changes app paths, plus `workflow_dispatch` | Simplest path from commit to live. The paths filter stops doc-only redeploys. The button covers a redeploy with no code change |
| D3 | Image tag | `latest` or `v1` | Commit SHA only | A moving tag makes a rollback unclear. A SHA is one commit |
| D4 | Update method | Bicep deploy in the pipeline | `az containerapp update --image`. ADR-003 | Only the image changes. Platform config stays as p17 created it |
| D5 | Names | Hard-coded in the YAML | Repository variables, including `CAPSTONE_ROOT` | Same workflow file for any subscription. No IDs or folder names in the file |
| D6 | Secrets in GitHub | Many secrets | Three: client, tenant, subscription IDs | These are identifiers. The app's secrets stay in Key Vault |
| D7 | Destroy | Button with no check | Typed word, checked before login, same concurrency lock | Deletion cannot be undone |
| D8 | Jobs | Several jobs | One `deploy` job (test job is phase 7) | Short pipeline, easy to read line by line |
| D9 | Identity cleanup on destroy | Manual only, or opt-in | Deleted by default (the audit found that destroy left the Entra app behind). Opt-out input `keep_entra_app`, default off. Manual steps in `code/README.md` as the fallback | A destroy that ends the course should leave nothing behind. Re-deploying after a destroy needs setup B and 2b again, so the keep flag is the way to skip that. The step is safe to re-run: an app that is already gone is reported and skipped |
| D10 | Folder for the project paths | Literal in the YAML | `CAPSTONE_ROOT` variable, read by the pre-flight check | The folder moves when the repository layout changes. One variable, one place to fix |
| D11 | Smoke test | `/health` only | The web page, 20 attempts 15 seconds apart, plus an API revision check (no `/health` call, because the API is private) | The user sees the page. The API alone can be healthy while the page is down |

## 5. Architecture

```mermaid
sequenceDiagram
  participant You as You: git push to main (app paths)
  participant GH as GitHub Actions runner
  participant Entra as Entra ID
  participant ACR as Container Registry
  participant ACA as Container Apps
  You->>GH: push to main
  GH->>GH: pre-flight: names set, folders exist
  GH->>Entra: OIDC token (subject repo:OWNER/REPO:ref:refs/heads/main)
  Entra-->>GH: short-lived Azure access token
  GH->>ACR: docker push both images (SHA tag)
  GH->>ACA: containerapp update --image (new revision), both apps
  GH->>ACA: curl web page (up to 5 min), then check the API revision (Provisioned)
  GH-->>You: summary with URLs; diagnostics only if a step failed
```

**Components**
- `deploy.yml`: trigger with paths and `workflow_dispatch`, permissions, concurrency, pre-flight, login, build and push, two updates, smoke test, summary, diagnostics.
- `destroy.yml`: manual trigger, confirmation check, login, group delete with 3 attempts, identity delete (unless `keep_entra_app` is ticked), verification.
- Entra app registration with one federated credential (`main` branch).
- Role assignments: `Contributor` on the resource group, `AcrPush` on the registry.
- GitHub secrets (3) and variables (5), listed in `code/README.md`.

## 6. State and contracts

- The pipeline keeps no state. The source of truth is Azure (resource names in the variables) and git (the commit that produced each image).
- Deploy pre-flight contract: the eight names in `CONFIG_NAMES` (`tests/test_workflows.py`) must be non-empty, and the two folders `APP_CONTEXT` and `DOCKER_DIR` must exist. Otherwise the run fails before login.
- Destroy inputs: `confirm` (string, required; must equal `destroy`) and `keep_entra_app` (boolean, default `false`, so the Entra identity is deleted unless you tick it).
- Smoke test contract: `GET https://<web-fqdn>/` returns HTTP 200 within 20 attempts. The API revision's `provisioningState` must read `Provisioned` within 20 attempts. Any other result fails the job. The `/health` route is not called from GitHub, because the API is private.
- Image names: `inventory-api:<SHA>` and `inventory-web:<SHA>`.

## 7. Data and memory

None in the pipeline. Images accumulate in the registry (Basic tier, no automatic purge). Add a retention rule or delete old tags as a day-2 task. Use `az acr repository show-tags` to list them.

## 8. Security and isolation

- OIDC trust is exact. The token is accepted only for the federated credential's subject, audience and issuer. A fork, another branch or another repository cannot match `repo:OWNER/REPO:ref:refs/heads/main`.
- No secret values in YAML. The test `test_no_literal_azure_ids_appear_in_the_workflow_files` fails if a GUID appears. The pre-flight step prints only names.
- Untrusted input is kept out of scripts. The confirmation text reaches the shell through an `env:` variable, not by pasting `${{ inputs.confirm }}` into the `run:` script. This prevents script injection.
- Minimal `permissions:` at the top of each file: `contents: read`, `id-token: write`.
- Actions are referenced by major version (`@v4`, `@v2`). Pinning to commit SHAs is phase 7.
- Limit of this design: one federated credential serves both workflows, so one identity can deploy and destroy. Split them in open question 1.
- Deleting the app registration (the default in destroy; `keep_entra_app` turns it off) needs a Microsoft Graph directory permission for the identity that runs destroy, and admin consent for it. The course choice is `Application.ReadWrite.All`; `Application.ReadWrite.OwnedBy` works only if the app owns itself. Check it with the read-only commands in `code/README.md` ("Permissions needed for the identity cleanup") before relying on the automated step. Without it, use the manual steps in the same README.
- The `production` environment changes the OIDC subject for the jobs that use it to `repo:OWNER/REPO:environment:production`. Both workflows use it, so one extra federated credential covers both. Without it, login fails. Added on 27 Nov (code/README.md setup 2b).
- The API is private (p17 ADR-004), so the pipeline never calls it over HTTP. It checks the revision state instead, and the health proof stays in p17.
- The announcement webhook URL is a credential. It is a secret, read through `env:`, and printed nowhere.
- Docker build context is p15's `code/`, and its `.dockerignore` keeps `.env` out of the image.

## 9. Failure modes

| Failure | What happens | Handling | Proof |
|---|---|---|---|
| Subject does not match (renamed repo or branch) | Login fails with "no matching federated identity" | Fix the federated credential's subject | Troubleshooting table, phase 1 |
| Service principal lacks `AcrPush` | Push is denied | Add the role on the registry | Phase 4.2 |
| Service principal lacks `Contributor` on the group | Update is refused | Add the role on the resource group | Phase 4.2 |
| Repository secret or variable missing, or `CAPSTONE_ROOT` wrong | Run fails before login, with the missing name or folder | Pre-flight step names it | `test_deploy_checks_configuration_before_login`, phase 4.1 |
| Only docs changed | No run starts | Paths filter | `test_deploy_has_a_paths_filter_for_app_changes`, phase 4.1 |
| New image does not start | Smoke test fails, job is red, diagnostics prints revisions and logs | Read the diagnostics. Roll back: revert the commit, or activate the previous revision | Phase 4.3 and phase 6 exercise (a) |
| Web page never answers 200 | Smoke test fails after 20 attempts | Diagnostics shows the last 80 log lines of each app | Phase 4.3 |
| API has external ingress (p17 not fixed) | The API check step fails with a message that names p17 ADR-004 | Fix the API in p17 stage 6.2, then re-run | Phase 4.3, phase 7 |
| API revision not Provisioned after 20 attempts | The new revision failed to provision | Diagnostics prints the revision list. Roll back (phase 6) | Phase 4.3 |
| The API health route checked from GitHub | Fails every run, because the API is private | The 27 Nov pass removed the check. The runner checks the revision state instead | Test `test_deploy_smoke_tests_the_web_page_and_checks_the_api_revision` |
| Test job fails (p15 tests) | `deploy` never starts. No Azure login happens | Read the red run. Fix p15 or the test, push again | Phase 7.1 exercise |
| Deploy waits at the reviewer gate, or login says "No matching federated identity" for `environment:production` | The job's OIDC subject is now `environment:production`, not the `main` subject | Add the second federated credential (code/README.md, setup 2b), and add the reviewer | Phase 7.2 |
| Announcement webhook fails | The announcement step warns. The deploy is already green | Check the URL and the channel, and re-run the workflow to announce again | Phase 7.3 |
| Announcement secret not set | The step prints a skip line and exits 0 | Expected until phase 7.3 is done | Phase 7.3 |
| Cold start longer than the retries | Smoke test fails although the app is fine | 20 attempts, 15 seconds apart, is about 5 minutes (up to about 8 with timeouts). Raise the count if needed | Phase 4.3 |
| Two pushes in quick succession | Second deploy waits for the first | Concurrency group queues, never cancels | Phase 4.1 (push twice) |
| Destroy with a wrong word | Step 1 fails. No Azure login happens | Check runs first | `test_destroy_checks_the_confirmation_before_login_and_delete`, phase 3 |
| Group delete fails once (network card still in use) | Retry after 60 seconds, up to 3 attempts | Delete step loop | Phase 5.2 |
| Identity delete denied (no Graph permission) | Identity step fails. Verification list shows what is left. The group is already gone, so re-run with `keep_entra_app` ticked to finish the rest by hand | Manual steps in `code/README.md` | Phase 5.3 |
| Destroy during a deploy | Destroy waits for the deploy | Shared concurrency group | Phase 5.1 |
| Workflow typo in a key | Pipeline does not run as intended | Offline tests catch missing keys, not every error. Add `actionlint` as an extra | Tests in phase 3 |
| Secret echoed in logs | GitHub masks secret values in logs | Values never printed. Test blocks GUIDs in files | Phase 3 |
| A diagnostics query fails | That line prints an error. The rest still prints | `set +e` and `exit 0` in the diagnostics step | Phase 4.3 |

## 10. Evaluation plan

- Offline: 22 test cases from 19 functions in `code/tests/test_workflows.py` (after the 27 Nov pass; it was 18 from 15). Phase 3 runs 10 cases, phase 4 brings it to 17, phase 5 to 18, and phase 7 to 22. A case skips if its file is missing. Run with `pytest` before each push. Nothing has been run yet.
- Live: three pushes to `main` that change app code. Record duration, result, and the revision name for each. Targets: all three green, each under 10 minutes.
- Live: one push that changes only `docs/` does not start a run. Record the Actions tab showing no run.
- Live: one destroy with a wrong word (must fail at step 1). Then one destroy with the right word on a throwaway environment (must delete the group, and must print the verification list).

## 11. Cost and latency budget

**Status of every figure below: an estimate.** Nothing here was measured on this project, and no rate was checked against a live pricing page on the day of this pass. Each line gives the formula, so the learner can put in today's rate and their own counts. Verify every rate before relying on it.

- **GitHub Actions minutes (estimate).** Formula: `billable minutes = max(0, deploys x minutes per run + destroys x minutes per run - included minutes)`. Estimate inputs: a deploy takes about 6 to 10 minutes on a standard Linux runner (measure in phase 8.1; 8 is the planning value), a destroy takes a few minutes more because of the 60-second gaps, and the Free plan includes 2,000 minutes for private repositories (rate and allowance: verify at github.com/pricing). Public repositories use standard runners at no charge. At 8 minutes a run, 2,000 minutes is about 250 runs. The deploy job's `test` job adds its own minutes (about 1 to 3 minutes, estimate), so add them to the count.
- **Azure while the environment is up (estimate).** The pipeline creates no resources, so it adds no fixed cost. The running cost is p17's. Formula for PostgreSQL Flexible Server: `monthly = compute hourly rate x 730 + storage GB x storage rate per GB-month + backup`. p17 DESIGN section 11 gives US$12.41 a month for B1ms before storage and backup, on the pricing page checked 23 Nov 2026. That figure is p17's estimate, and it is not re-checked here. Use the Azure pricing calculator with the rates for your region.
- **Registry storage (estimate).** Formula: `monthly = Basic daily fee x 30 + max(0, stored GB - included GB) x storage rate`. Each deploy adds two images, so stored GB grows by about `2 x image size` per run unless old tags are deleted. Check the size once a month (`az acr show-usage --name "$ACR_NAME"`, verify flags with `--help`). The included storage and the fee are rates to verify.
- **Per deploy, Azure side (estimate).** An update creates a new revision, and the only per-run cost is the image storage above. Container Apps usage follows traffic. p17's apps are expected to stay inside the free grant at low traffic. That is an expectation, not a measured result.
- **Latency (estimate).** Push to live = test job + build and push + two revision updates + smoke test + API revision check. Planning target: under 10 minutes for one run. Measure it in phase 8.1.
- **Entra ID.** App registrations and federated credentials have no charge at the time of this pass (verify).

## 12. Open questions

1. Split the identity. A narrow app registration for deploy (update images only), and a separate one for destroy, each with its own federated credential.
2. Environments (`production`) with a required reviewer for deploy and destroy: **written into both workflows on 27 Nov** (`environment: production`). The reviewer and the second federated credential (`repo:OWNER/REPO:environment:production`) are set up by hand (code/README.md, setup 2b). Still open: the reviewer is not yet tested live.
3. A test job (`pytest` for p15) that the deploy job needs: **written on 27 Nov** (`deploy.yml` job `test`, `needs: test`). Still open: p15's tests have not been run offline in CI, and may need changes.
4. Pin the third-party actions to commit SHAs: **guidance written on 27 Nov** (note at the top of `deploy.yml`). The SHAs are not filled in, because they cannot be checked offline. Still open until the learner pins them.
5. Move from `az containerapp update` to Bicep, so the image and the platform config change together (ADR-003 lists the alternative).
6. A rollback workflow with an input for a revision name.
7. Decide whether the destroy identity should be a separate app with `Application.ReadWrite.OwnedBy`, so the deploy identity never needs directory rights. **Changed 28 Nov:** destroy now deletes the Entra app by default (`keep_entra_app` opts out, and the step is idempotent), so this question is more pressing: the destroy job holds the broad Graph permission, and the deploy identity shares it. Still open; the learner decides.

## 13. Four senior interview questions

1. **Why OIDC instead of a client secret in GitHub?**
   Hint: there is no long-lived credential to leak or rotate. Each run gets a token that Entra accepts only for one subject, such as one branch of one repository.
2. **What exactly does the federated credential check?**
   Hint: issuer, audience and subject. A fork, another branch or a renamed repository gets a different subject, so the login fails. Name the three checks in order.
3. **Why is destroy a separate manual workflow with a typed word, and why does it share the deploy's concurrency group?**
   Hint: deletion is irreversible, so an accidental trigger must be impossible. Sharing the lock stops a destroy from racing a deploy, which leaves a half-built environment.
4. **The smoke test passes, but /chat returns errors after the deploy. What does the pipeline miss, and what would you add?**
   Hint: `/health` checks that the process answers, not that the agent works. Add a synthetic chat call with the key and an assertion on the reply, and a rollback path. Name the cost of that extra call.
