# p18: Automate it, push code and get a deployment (system design)

**Status:** designed and written, not run. Course: "Automate it: push code, get a deployment" (CI and CD, GitHub OIDC to the cloud). Cloud: Azure, per `../../../../TRIP_BUDDY_HANDOFF.md` and ADR-002. Workflows: [`code/.github/workflows/`](../code/.github/workflows/).
**Architecture:** the app is p15's. The platform is p17's. Read those DESIGNs first. This document covers only the pipeline and the trust between GitHub and Azure.
**Fix pass:** 27 Nov 2026. Scope table added, paths filter, `workflow_dispatch`, pre-flight check, web smoke test, diagnostics, summary, Entra identity cleanup on destroy, cost figures, ADR-002 and ADR-003.

## Scope from the site page

Source: the course page `AWS-Capstone/inventory-aws-github-actions/` on the learner's site. Each row is one deliverable, lab, check or exercise from that page. Status: **Covered** (already in this project), **Added** (this pass), **Out of scope** (with the reason).

| # | Site deliverable | Where we cover it | Status |
|---|---|---|---|
| R1 | Push to main starts a deploy | `deploy.yml` `on.push`, Phase 4.1 | Covered |
| R2 | Only app changes deploy (paths filter) | `deploy.yml` `on.push.paths`, Phase 4.1, test 10 | Added |
| R3 | Run workflow button on the deploy (`workflow_dispatch`) | `deploy.yml` `on.workflow_dispatch`, Phase 4.1, test 11 | Added |
| R4 | Manual destroy with a typed confirm | `destroy.yml` `confirm` input, Phase 5.1 (word is `destroy`, F5; the site's word is DELETE, same catch) | Covered |
| R5 | Delete-everything also removes shared identity (site's `delete_shared`) | `destroy.yml` `delete_identity` input, Phase 5.3. Maps to the Entra identity because ACR and Key Vault go with the group | Added |
| R6 | Stop early when a setting is missing | "Check repository configuration" step, Phase 4.1, test 12 | Added |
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
| R24 | Smoke test the web page: HTTP 200 for up to 5 minutes | `deploy.yml` smoke step, Phase 4.3, test 9 | Added |
| R25 | Smoke test the API (`/health`) | Same step, Phase 4.3 | Covered |
| R26 | Summary box with the URL, region and image tag | `deploy.yml` summary step, Phase 4.3. Model not shown: this pipeline sets no model | Added |
| R27 | Diagnostics on failure: events, task stop reasons, last log lines | `deploy.yml` diagnostics step (`failure()`), Phase 4.3, test 13 | Added |
| R28 | Troubleshooting table | `docs/PHASES.md` troubleshooting, extended for Azure | Covered |
| R29 | Destroy retries three times, a minute apart | `destroy.yml` delete step, Phase 5.2 | Added |
| R30 | Verification list after destroy (empty means gone) | `destroy.yml` verify step, Phase 5.3 | Added |
| R31 | Teardown order: deployment first, identity last | `destroy.yml` order, Phase 5.3, test 15 | Covered |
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

**Count:** 51 rows. Covered 30, added 12, out of scope 9. Every out-of-scope row has a reason and, where a swap is involved, an ADR (ADR-002 for Azure, ADR-003 for the image update).

## 1. Problem framing

Every change to the inventory agent should reach the live URL without anyone logging in to Azure by hand. Tearing the environment down should be one deliberate action, not something that happens by accident. A change to the docs or the tests should not redeploy the app.

**CI and CD in plain words.** Continuous integration (CI) checks each change automatically: it builds, runs tests and reports the result. Continuous delivery (CD) takes a passing build and puts it in an environment without a manual copy step. This pipeline does the CD part: build two images, push them, point the apps at them, and check the result. Its first CI piece is the smoke test that loads the live web page and the API. The offline workflow tests run on your machine with `pytest` in `code/`. No job runs them yet. Adding them as a gate is phase 7 (open question 3).

Who asks: the learner, who will own the pipeline the way a team would.

## 2. Requirements

**Functional**
- F1. A push to `main` that changes app code builds and deploys both images. A push that changes only docs does not start the deploy.
- F2. Azure login uses OIDC. No Azure password or client secret is stored in GitHub.
- F3. Images are tagged with the commit SHA, so every deploy traces to one commit.
- F4. A smoke test calls the web page (`GET /`) and the API (`GET /health`) after the update. Each gets 20 attempts, 15 seconds apart, and must return HTTP 200. Typically about 5 minutes. Worst case about 8 minutes, when every request runs into its 10-second timeout.
- F5. Destroy is manual (`workflow_dispatch`) and needs the typed word `destroy`. The check runs before any login.
- F6. Workflow files are checked offline by pytest: triggers, the paths filter, `workflow_dispatch`, OIDC permission, secret names, the pre-flight check, the diagnostics step, the confirm input, the destroy order, and no GUIDs or hard-coded project folder.
- F7. A missing repository secret or variable stops the deploy before any Azure call, and the message names the missing setting but never prints a value.
- F8. A failed deploy prints the evidence (image tags, revisions, replicas, last 80 log lines) in its log, without a person running commands.
- F9. Destroy can also delete the Entra app registration, its service principal and its federated credential, in that order, when `delete_identity` is ticked. The run ends with a verification list.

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
| Load balancer health check | `curl` smoke test on the web page and `/health` | `deploy.yml` |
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
| D9 | Identity cleanup on destroy | Manual only, or always | Opt-in input `delete_identity`, default off. Manual steps in `code/README.md` as the fallback | Destroy is routine between sessions. Deleting the identity stops the next deploy's login until setup B is repeated |
| D10 | Folder for the project paths | Literal in the YAML | `CAPSTONE_ROOT` variable, read by the pre-flight check | The folder moves when the repository layout changes. One variable, one place to fix |
| D11 | Smoke test | `/health` only | Web page and `/health`, both with 20 attempts 15 seconds apart | The user sees the page. The API alone can be healthy while the page is down |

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
  GH->>ACA: curl web page and GET /health (up to 5 min each)
  GH-->>You: summary with URLs; diagnostics only if a step failed
```

**Components**
- `deploy.yml`: trigger with paths and `workflow_dispatch`, permissions, concurrency, pre-flight, login, build and push, two updates, smoke test, summary, diagnostics.
- `destroy.yml`: manual trigger, confirmation check, login, group delete with 3 attempts, optional identity delete, verification.
- Entra app registration with one federated credential (`main` branch).
- Role assignments: `Contributor` on the resource group, `AcrPush` on the registry.
- GitHub secrets (3) and variables (5), listed in `code/README.md`.

## 6. State and contracts

- The pipeline keeps no state. The source of truth is Azure (resource names in the variables) and git (the commit that produced each image).
- Deploy pre-flight contract: the eight names in `CONFIG_NAMES` (`tests/test_workflows.py`) must be non-empty, and the two folders `APP_CONTEXT` and `DOCKER_DIR` must exist. Otherwise the run fails before login.
- Destroy inputs: `confirm` (string, required; must equal `destroy`) and `delete_identity` (boolean, default `false`).
- Smoke test contract: `GET https://<web-fqdn>/` and `GET https://<api-fqdn>/health` each return HTTP 200 within 20 attempts. Any other result fails the job. The `/health` body is `{"status":"ok"}` (p15).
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
- Deleting the app registration (`delete_identity`) needs a Microsoft Graph directory permission for the identity that runs destroy, and admin consent for it. Verify it in your tenant before relying on the automated step. Without it, use the manual steps in `code/README.md`.
- Docker build context is p15's `code/`, and its `.dockerignore` keeps `.env` out of the image.

## 9. Failure modes

| Failure | What happens | Handling | Proof |
|---|---|---|---|
| Subject does not match (renamed repo or branch) | Login fails with "no matching federated identity" | Fix the federated credential's subject | Troubleshooting table, phase 1 |
| Service principal lacks `AcrPush` | Push is denied | Add the role on the registry | Phase 4.2 |
| Service principal lacks `Contributor` on the group | Update is refused | Add the role on the resource group | Phase 4.2 |
| Repository secret or variable missing, or `CAPSTONE_ROOT` wrong | Run fails before login, with the missing name or folder | Pre-flight step names it | Test 12, phase 4.1 |
| Only docs changed | No run starts | Paths filter | Test 10, phase 4.1 |
| New image does not start | Smoke test fails, job is red, diagnostics prints revisions and logs | Read the diagnostics. Roll back: revert the commit, or activate the previous revision | Phase 4.3 and phase 6 exercise (a) |
| Web page or `/health` never answers 200 | Smoke test fails after 20 attempts for that URL | Diagnostics shows the last 80 log lines of each app | Phase 4.3 |
| Cold start longer than the retries | Smoke test fails although the app is fine | 20 attempts, 15 seconds apart, is about 5 minutes (up to about 8 with timeouts). Raise the count if needed | Phase 4.3 |
| Two pushes in quick succession | Second deploy waits for the first | Concurrency group queues, never cancels | Phase 4.1 (push twice) |
| Destroy with a wrong word | Step 1 fails. No Azure login happens | Check runs first | Test 7, phase 3 |
| Group delete fails once (network card still in use) | Retry after 60 seconds, up to 3 attempts | Delete step loop | Phase 5.2 |
| Identity delete denied (no Graph permission) | Identity step fails. Verification list shows what is left | Manual steps in `code/README.md` | Phase 5.3 |
| Destroy during a deploy | Destroy waits for the deploy | Shared concurrency group | Phase 5.1 |
| Workflow typo in a key | Pipeline does not run as intended | Offline tests catch missing keys, not every error. Add `actionlint` as an extra | Tests in phase 3 |
| Secret echoed in logs | GitHub masks secret values in logs | Values never printed. Test blocks GUIDs in files | Phase 3 |
| A diagnostics query fails | That line prints an error. The rest still prints | `set +e` and `exit 0` in the diagnostics step | Phase 4.3 |

## 10. Evaluation plan

- Offline: 18 test cases from 15 functions in `code/tests/test_workflows.py`. Phase 3 runs 10 cases, phase 4 brings it to 17, phase 5 to 18. A case skips if its file is missing. Run with `pytest` before each push.
- Live: three pushes to `main` that change app code. Record duration, result, and the revision name for each. Targets: all three green, each under 10 minutes.
- Live: one push that changes only `docs/` does not start a run. Record the Actions tab showing no run.
- Live: one destroy with a wrong word (must fail at step 1). Then one destroy with the right word on a throwaway environment (must delete the group, and must print the verification list).

## 11. Cost and latency budget

Figures were read from the pricing pages named below. They were not measured on this project. Verify on the day before relying on them.

- **GitHub Actions runner time.** A deploy takes about 6 to 10 minutes on a standard Linux runner. Public repositories get standard runners free. A private repository on the Free plan gets 2,000 included minutes a month (verify at github.com/pricing). At 8 minutes a deploy, that is about 250 deploys a month before any paid minutes. A destroy takes a few minutes more because of the 60-second gaps between attempts.
- **Azure while the environment is up.** The pipeline creates no resources, so it adds no fixed cost. The running cost is p17's: PostgreSQL B1ms is about US$12.41 a month before storage and backup (p17 DESIGN section 11, pricing page 23 Nov 2026). Verify with the Azure pricing calculator.
- **Registry storage.** Each deploy adds two images. Basic tier storage is included up to a limit, and each image adds to the total. Check the registry's size once a month (`az acr show-usage --name "$ACR_NAME"`, verify flags with `--help`).
- **Per deploy, Azure side.** An update costs almost nothing beyond the image storage. Container Apps usage follows traffic, and p17's apps stay inside the free grant at low traffic (verify).
- **Latency.** Push to live is the build and push time, plus the two revision updates, plus the smoke tests. Target under 10 minutes.
- **Entra ID.** App registrations and federated credentials have no charge.

## 12. Open questions

1. Split the identity. A narrow app registration for deploy (update images only), and a separate one for destroy, each with its own federated credential.
2. Add GitHub environments (`production`) with required reviewers for destroy and deploy. The subject claim then becomes `repo:OWNER/REPO:environment:production`, which needs its own federated credential.
3. Add a test job (`pytest` for p15) that the deploy job needs, so a failing test blocks the deploy.
4. Pin the third-party actions to commit SHAs.
5. Move from `az containerapp update` to Bicep, so the image and the platform config change together (ADR-003 lists the alternative).
6. A rollback workflow with an input for a revision name.
7. Decide whether the destroy identity should be a separate app with `Application.ReadWrite.OwnedBy`, so the deploy identity never needs directory rights.

## 13. Four senior interview questions

1. **Why OIDC instead of a client secret in GitHub?**
   Hint: there is no long-lived credential to leak or rotate. Each run gets a token that Entra accepts only for one subject, such as one branch of one repository.
2. **What exactly does the federated credential check?**
   Hint: issuer, audience and subject. A fork, another branch or a renamed repository gets a different subject, so the login fails. Name the three checks in order.
3. **Why is destroy a separate manual workflow with a typed word, and why does it share the deploy's concurrency group?**
   Hint: deletion is irreversible, so an accidental trigger must be impossible. Sharing the lock stops a destroy from racing a deploy, which leaves a half-built environment.
4. **The smoke test passes, but /chat returns errors after the deploy. What does the pipeline miss, and what would you add?**
   Hint: `/health` checks that the process answers, not that the agent works. Add a synthetic chat call with the key and an assertion on the reply, and a rollback path. Name the cost of that extra call.
