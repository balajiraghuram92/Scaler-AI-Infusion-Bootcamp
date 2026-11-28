# p18 Automate it: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist". Keep the answer keys hidden until the learner has answered.

- Learner folder: `excersices/Capstone-Practice/p18-inventory-github-actions/`. Mirror the reference layout inside it: `code/.github/workflows/`, `code/tests/`, `code/requirements.txt`. All "Files" paths are relative to the learner folder.
- Reference: `excersices/AWS-Capstone-Projects/p18-inventory-github-actions/code/`. All "Reference" paths and line numbers are relative to that folder. The line numbers were read on 27 Nov 2026 after the fix pass. `destroy.yml` line numbers were re-read on 28 Nov 2026 after the `keep_entra_app` change. The reference was never run, so it can be wrong. Read the "Known reference issues" line of each stage before the learner runs anything.
- The workflows build images from p15 (app) and p17 (Dockerfiles), and update the apps that p17 created. Read p17's `docs/STAGES.md` first, and finish p17 phases 0 to 6 before phase 4 here.
- The reference workflows read the project root from the `CAPSTONE_ROOT` repository variable (`deploy.yml:33`). Set it to the folder, from the repo root, that holds the learner's p15 and p17 folders. Without it, the pre-flight check stops the run (stage 4.1).

**Cost rule (read before every stage).**
- Azure: the resources built by p17 bill while they exist (PostgreSQL B1ms is the largest cost, p17 DESIGN section 11). A push to `main` that changes app code updates live apps. Each session that touches Azure ends with teardown.
- Teardown: the right-word run of `destroy-inventory` (phase 5, on a throwaway environment only), or `bash code/deploy/99-teardown.sh` from the p17 folder. Stopping means teardown. The next session starts again from p17 scripts 01 to 06, which costs about 40 minutes each time. That is the price of not leaving resources running.
- GitHub: hosted runner minutes. Check the plan's included minutes for the repository's visibility (DESIGN section 11).
- Read-only and offline stages change nothing in Azure. End those with a check that the group state is what you expect (`az group exists --name "$AZ_RESOURCE_GROUP"`).

## Module warm-up (once, before Phase 1)

1. Why is a client secret in GitHub worse than OIDC for this pipeline?
2. What three values does a federated credential compare, and what happens when one differs?
3. Why does `destroy.yml` pass the typed word through `env:` and not into the `run:` script?
4. Why does `tests/test_workflows.py` accept both `"on"` and `True` as the trigger key?

<details><summary>Answer key (tutor only)</summary>

1. A client secret is long-lived, must be rotated by hand, and works from anywhere it is read (`docs/adr/ADR-001-oidc-over-client-secret.md:17`). OIDC issues a short-lived token per run.
2. Issuer, audience and subject. A different branch, repository or environment gives a different subject, so the login fails. The error names no subject (`docs/adr/ADR-001-oidc-over-client-secret.md:24`).
3. Pasting `${{ inputs.confirm }}` into a shell script lets the typed text run as shell code. Through `env:`, the text is only data (`destroy.yml:38-39`, DESIGN section 8).
4. YAML 1.1 reads the bare key `on` as the boolean `True`. GitHub reads it as text. `triggers()` at `tests/test_workflows.py:37-38` handles both.

</details>

## Phase 0: Read and copy

Delivers: you can say what each `uses:` and `run:` line does, and the workflow files sit at the repo root. Done when: you can explain each block, and `ls .github/workflows` at the repo root lists two files.

### Stage 0.1: Read deploy.yml line by line

**Goal:** the learner can explain every block of `deploy.yml`.

**Files the learner creates or edits:** none. The learner keeps notes.

**Reference:** `code/.github/workflows/deploy.yml:1-219`. Blocks (27 Nov pass numbering): header and SHA note 1-10, name 11, trigger 13-22 (push with paths 18-21, workflow_dispatch 22), permissions 24-26, concurrency 28-30, env 32-39, test job 41-64, deploy job 66-72 (needs 67, environment 70), pre-flight 75-101, login 103-108, build and push 110-121, update api 123-126, update web 128-129, smoke test 131-145, API revision check 147-167, summary 169-178, announcement 180-195, diagnostics 197-219.

**Concepts to look up:** `on: push: branches`, `paths:`, `workflow_dispatch`, top-level `permissions`, `id-token: write`, `concurrency.group`, `cancel-in-progress`, `env:`, `${{ vars.NAME }}`, `${{ secrets.NAME }}`, `uses:` versus `run:`, `$GITHUB_SHA`, `$GITHUB_ENV`, `$GITHUB_STEP_SUMMARY`, `if: failure()`, `timeout-minutes`.

**Concept questions before coding:**
1. What does `permissions: contents: read` stop the job from doing?
2. What is the difference between `uses:` and `run:`?

<details><summary>Answer key (tutor only)</summary>

1. Writing to the repository. The job can read code and must request `id-token: write` to log in with OIDC (`deploy.yml:24-26`).
2. `uses:` runs a published action (`actions/checkout@v4`, `azure/login@v2`). `run:` runs shell commands on the runner.

</details>

**Pseudocode:**
1. Walk the file top to bottom in the blocks listed above.
2. For each block, write one sentence on what it does and why it is there.
3. Name the two `uses:` lines and what each one does.
4. Explain why the build step writes `API_IMAGE` and `WEB_IMAGE` into `GITHUB_ENV` (`deploy.yml:120-121`), and which later steps read them (`deploy.yml:126`, `:129`, and the summary at `:176-177`).

**Learner writes:** notes only. One sentence per block.

**Review checklist (tutor):**
1. The learner names all 14 blocks in order.
2. The learner says `concurrency` never cancels a running deploy (`cancel-in-progress: false`, line 24).
3. The learner explains the tag is `$GITHUB_SHA` (line 82).
4. The learner says where the Azure values come from (secrets and variables), and that none is a password.

**Common mistakes:**
- Taking `${{ }}` for shell. It is replaced by GitHub before the shell runs.
- Thinking `cancel-in-progress: false` means no concurrency. The queue still exists; the running job is not cancelled.
- Missing `id-token: write` in a copied file. Point at `deploy.yml:26`.

**Verify:** the learner answers the two concept questions without help. No command is run. Teardown: nothing changed in Azure. Confirm with `az group exists --name "$AZ_RESOURCE_GROUP"` only if you need to know its state.

**Known reference issues:** none. The two `GITHUB_ENV` values are read by the update, smoke and summary steps.

**Recall questions after the stage:**
1. Why is `id-token: write` needed?
2. What is `$GITHUB_SHA` used for?
3. What does `concurrency` protect?

<details><summary>Answer points (tutor only)</summary>

1. Login through OIDC.
2. Traceability from the image to the commit (DESIGN N5).
3. The shared lock with a queue, no cancellation.

</details>

**Done when:** the learner explains all 14 blocks.

### Stage 0.2: Read destroy.yml and copy the folder

**Goal:** the workflows are in `<repo root>/.github/workflows/`, and the learner can say what `destroy.yml` does before any login.

**Files the learner creates or edits:** `<repo root>/.github/workflows/deploy.yml` and `destroy.yml` (copies, not edits).

**Reference:** `code/.github/workflows/destroy.yml:1-115` (trigger and inputs 7-18, permissions 20-22, concurrency 24-26, env 28-29, environment 35, check 37-44, login 46-51, group delete 53-68, identity 70-96 with the Graph note at 77-79, verify 98-115). `code/README.md`, section "Important: copy the .github folder to the repo root".

**Concepts to look up:** `workflow_dispatch`, `inputs:` with `required`, `type` and `default`, `::error::` and `::warning::` annotations, `az group delete --yes`, `mkdir -p`, `cp`.

**Concept questions before coding:**
1. Why must the workflow files be at the repo root?
2. Why is the destroy workflow manual?

<details><summary>Answer key (tutor only)</summary>

1. GitHub reads workflows only from `<repo root>/.github/workflows/` (`code/README.md`, "Important" section).
2. Deletion cannot be undone, so no push or schedule may trigger it (DESIGN D7).

</details>

**Pseudocode:**
1. From the repo root, create `.github/workflows` with `mkdir -p`.
2. Copy the two `.yml` files from the reference into the repo root with `cp`, and into the learner folder's `code/.github/workflows/` so the offline tests have files to read. The learner folder copy is the one the tests and the phase stages edit.
3. List the folder. Confirm the two names.
4. Walk `destroy.yml` and say what happens before the login step (lines 37-44), and what the `keep_entra_app` input does (lines 14-18).

**Learner writes:** the copy commands in its own shell. No new file. The copies at the repo root are the course step. Phases 4 and 5 then rewrite the learner folder copy block by block, and the root copy is refreshed at the end of stages 4.1 and 5.1.

**Review checklist (tutor):**
1. The files are at `<repo root>/.github/workflows/`, not under `code/`.
2. The learner can say the confirm check runs before the login (check step at line 37, login at line 46).
3. The learner knows `workflow_dispatch` only works from the default branch (PHASES troubleshooting table).
4. The learner knows `keep_entra_app` defaults to off, so the identity is deleted unless it is ticked (line 18).
5. No file was edited to hard-code a value.

**Common mistakes:**
- Copying into `code/.github/`. The workflows never run. Point at the README note.
- Thinking the destroy workflow runs on push. It is manual only.
- Copying the folder but not committing it. The Actions tab stays empty.

**Verify:** `ls .github/workflows` from the repo root lists `deploy.yml` and `destroy.yml`. Teardown: no Azure change in this stage. Check `az group exists --name "$AZ_RESOURCE_GROUP"` matches what you expect.

**Known reference issues:** `deploy.yml:33` (`CAPSTONE_ROOT`) must be set as a repository variable. Otherwise the pre-flight step fails with "Missing CAPSTONE_ROOT", which is the intended stop.

**Recall questions after the stage:**
1. Where does GitHub look for workflows?
2. What does the destroy check do first?
3. Why is `destroy` a manual trigger?

<details><summary>Answer points (tutor only)</summary>

1. Only that folder at the repo root.
2. Exits with an error before any Azure call.
3. Accidental triggers must be impossible.

</details>

**Done when:** `ls .github/workflows` lists both files and the learner has explained the check order.

**Phase 0 end (tutor):**

- **Evidence Ledger prompt:** Ask the learner to report **Ran & Passed** (commands and output, for example the `ls`), **Read statically** (the lines reviewed), **Untested** (anything not run).

**Interview questions** (the four questions are visible; the hints are collapsed):

1. Why does a workflow file have to be at the repo root?
   <details><summary>Answer hint</summary>

   GitHub reads workflows only from there (`code/README.md`).

   </details>

2. What would a reviewer check first in a workflow file?
   <details><summary>Answer hint</summary>

   The `permissions` block and the triggers.

   </details>

3. Which lines in `deploy.yml` decide what a push can change?
   <details><summary>Answer hint</summary>

   `on:`, the `branches` list and the `paths` list (`deploy.yml:13-22`).

   </details>

4. How would you show that a workflow reads no secret value?
   <details><summary>Answer hint</summary>

   Only `secrets.*` and `vars.*` references appear, never a literal. The GUID test is `tests/test_workflows.py:99-103`.

   </details>

## Phase 1: OIDC trust (extra)

Delivers: an Entra app registration with a federated credential for `main`, and the role assignments. Done when: the federated credential subject and the role list both show the expected values. Entra ID setup may need an approval in your tenant.

### Stage 1.1: App registration and federated credential

**Goal:** an app registration exists, has a service principal, and has one federated credential with the subject `repo:OWNER/REPO:ref:refs/heads/main`.

**Files the learner creates or edits:** a setup script of your own, for example `code/setup/oidc-setup.sh` in the learner folder. The reference has no script for this stage; it is the step this project leaves to you.

**Reference:** `code/README.md`, "Setup order" steps 2 and 5 (issuer, audience, subject), `docs/adr/ADR-001-oidc-over-client-secret.md:11` (the decision), `docs/adr/ADR-002-azure-instead-of-aws.md` (why Entra replaces IAM), DESIGN section 5 (components).

**Concepts to look up:** `az ad app create`, `az ad sp create`, `az ad app federated-credential create --id --parameters` (the JSON fields `name`, `issuer`, `subject`, `audiences`), `az ad app federated-credential list --id --query "[].subject" -o tsv`. Verify flags with `--help`; they are not checked against the CLI in this review.

**Concept questions before coding:**
1. What exactly does the subject claim contain for a push to `main`?
2. Why is the audience `api://AzureADTokenExchange`?

<details><summary>Answer key (tutor only)</summary>

1. `repo:OWNER/REPO:ref:refs/heads/main` (`code/README.md`, setup step 2). Renaming the repository or the branch changes it.
2. It is the audience GitHub's OIDC token uses for Entra token exchange (`code/README.md`, setup step 2).

</details>

**Pseudocode:**
1. Create the app registration with a name you choose. Record its object ID and client ID in your notes (not in a file in the repo).
2. Create its service principal.
3. Create a federated credential with the issuer `https://token.actions.githubusercontent.com`, the audience above, and the subject for your `OWNER/REPO` and `main`.
4. List the federated credentials and check the subject.

**Learner writes:** the setup script, with the four steps. No secret value; a federated credential needs none.

**Review checklist (tutor):**
1. No client secret is created (`az ad app credential reset` must not appear). That is the point of OIDC (ADR-001).
2. The subject uses the learner's real `OWNER/REPO`, and `ref:refs/heads/main`.
3. The issuer and audience match the README exactly.
4. The learner records IDs outside the repo.

**Common mistakes:**
- `ref:refs/heads/master` on a repo whose default branch is `main`. Login fails.
- A wrong repository name casing. Subjects are exact.
- Creating a client secret out of habit. Point at ADR-001 line 17.

**Verify:** `az ad app federated-credential list --id <app-object-id> --query "[].subject" -o tsv` shows the subject. Teardown: nothing billable. Entra objects have no cost; confirm the p17 group state with `az group exists --name "$AZ_RESOURCE_GROUP"`.

**Known reference issues:** the reference gives no script for this stage. The subject format is written from memory and must be checked on first use (`code/README.md`, "Verify on first install", item 2).

**Recall questions after the stage:**
1. Which three things does Entra check on the token?
2. Why no client secret?
3. What breaks if the repository is renamed?

<details><summary>Answer points (tutor only)</summary>

1. Issuer, audience, subject.
2. OIDC removes the stored credential (ADR-001).
3. The federated credential must be updated to the new subject.

</details>

**Done when:** the subject list shows exactly `repo:OWNER/REPO:ref:refs/heads/main`.

### Stage 1.2: Role assignments

**Goal:** the service principal holds `Contributor` on the resource group and `AcrPush` on the registry, and nothing wider.

**Files the learner creates or edits:** the same setup script, with the role steps.

**Reference:** `code/README.md`, setup step 3 and "Permissions needed for the identity cleanup" (the Graph permission is needed only for destroy's identity step), DESIGN section 4 D4 and section 9 (the failure rows for `AcrPush` and `Contributor`).

**Concepts to look up:** `az role assignment create --assignee-object-id --assignee-principal-type ServicePrincipal --role Contributor --resource-group`, `--role AcrPush --scope <registry id>`, `az role assignment list --assignee <client id> --resource-group "$AZ_RESOURCE_GROUP" -o table`.

**Concept questions before coding:**
1. Why `Contributor` on the group and not `Owner`?
2. Why `AcrPush` and not `AcrPull` for this identity?

<details><summary>Answer key (tutor only)</summary>

1. The pipeline updates apps and deletes the group; it does not change role assignments. `Owner` would allow granting roles.
2. The pipeline pushes images (`deploy.yml:118-119`).

</details>

**Pseudocode:**
1. Read the registry ID and the group ID from the p17 resources.
2. Assign `AcrPush` at the registry scope to the service principal.
3. Assign `Contributor` at the group scope to the service principal.
4. List the role assignments for the service principal.

**Learner writes:** the two role steps in the setup script.

**Review checklist (tutor):**
1. Exactly two roles. No `Owner`, no `User Access Administrator`.
2. `AcrPush` is scoped to the registry, not the group.
3. The principal type is `ServicePrincipal`.
4. The learner can name the scope of each role: the registry for `AcrPush`, the group for `Contributor`.

**Common mistakes:**
- `AcrPull` only. The push step gets "denied" (PHASES troubleshooting table).
- `Contributor` at subscription scope. Works, but wider than needed.
- Assigning before the service principal exists. The create fails.

**Verify:** `az role assignment list --assignee "<client id>" --resource-group "$AZ_RESOURCE_GROUP" -o table` lists `Contributor`. The registry's list lists `AcrPush`. Teardown: role assignments are free; the group state is checked as in stage 1.1.

**Known reference issues:** none in the reference, which gives no script for roles.

**Recall questions after the stage:**
1. What does `AcrPush` add over `AcrPull`?
2. Why scope roles to resources?
3. What does `Contributor` on the group let the pipeline do?

<details><summary>Answer points (tutor only)</summary>

1. Push permission to the registry.
2. The blast radius is the resource, not the subscription.
3. Change resources, not permissions.

</details>

**Done when:** the role list shows both roles at the expected scopes.

**Phase 1 end (tutor):**

- **Evidence Ledger prompt:** Ask the learner to report **Ran & Passed** (the subject list and the role list, with output), **Read statically** (the setup script), **Untested** (a real login from GitHub, which phase 4 tests).

**Interview questions** (the four questions are visible; the hints are collapsed):

1. Why no client secret?
   <details><summary>Answer hint</summary>

   Nothing long-lived to leak or rotate (ADR-001).

   </details>

2. What three values does an Entra federated credential check?
   <details><summary>Answer hint</summary>

   Issuer, audience and subject.

   </details>

3. What breaks if the repository is renamed?
   <details><summary>Answer hint</summary>

   The subject no longer matches; login fails.

   </details>

4. Why is `Contributor` on the group enough for the pipeline, and what does it still not allow?
   <details><summary>Answer hint</summary>

   It can update apps and delete the group, but cannot grant roles. The identity cleanup needs a directory permission that `Contributor` does not give (`code/README.md`).

   </details>

## Phase 2: Secrets and variables (extra)

Delivers: three GitHub secrets and five GitHub variables, with names that match the workflows. Done when: the Actions settings list the eight names, and no value is in any file.

### Stage 2.1: The three secrets

**Goal:** `AZURE_CLIENT_ID`, `AZURE_TENANT_ID` and `AZURE_SUBSCRIPTION_ID` exist as GitHub secrets.

**Files the learner creates or edits:** none in the repo. Values go into GitHub only.

**Reference:** `code/README.md`, "GitHub settings (names only)" (names and use), `code/README.md`, "Values are never written in any file", `code/.env.example:4-7` (names only), `code/.github/workflows/deploy.yml:77-79` (pre-flight) and `:106-108` (login).

**Concepts to look up:** GitHub Settings > Secrets and variables > Actions, `${{ secrets.NAME }}`, log masking, `gh secret list` (read-only; verify flags with `--help`).

**Concept questions before coding:**
1. Why are these three values "not passwords"?
2. Why does masking not make a secret safe to print?

<details><summary>Answer key (tutor only)</summary>

1. They identify the app and the tenant. No credential grants access without the OIDC token (`code/README.md`, GitHub settings table).
2. Masking hides an exact match in logs. A transformed or split value can still leak.

</details>

**Pseudocode:**
1. Open the repository's Actions secrets page.
2. Add `AZURE_CLIENT_ID` with the app's client ID.
3. Add `AZURE_TENANT_ID` and `AZURE_SUBSCRIPTION_ID`.
4. Check the three names against `deploy.yml:77-79` and `:106-108`.

**Learner writes:** the three secrets in GitHub. No file.

**Review checklist (tutor):**
1. The names match `deploy.yml:77-79`, `:106-108` and `destroy.yml:49-51` exactly.
2. No value is in a repo file, a notebook shared with others, or a chat message.
3. The learner knows these are IDs, not passwords.
4. The learner pastes only names from `gh secret list`, never a value.

**Common mistakes:**
- `AZURE_CLIENT_SECRET` added. It is not used; the design has no client secret (ADR-001).
- Name typos such as `AZURE_CLIENTID`. The pre-flight step reports the missing name.
- Pasting the values into a commit. Check the history.

**Verify:** `gh secret list` (read-only) shows the three names. Pass: names only, no values printed.
Teardown: GitHub secrets cost nothing. No Azure change in this stage.

**Known reference issues:** none.

**Recall questions after the stage:**
1. What is the difference between a secret and a variable here?
2. Why does no value go in a file?
3. What happens with a misspelled name?

<details><summary>Answer points (tutor only)</summary>

1. Both are stored by GitHub; the split follows sensitivity and what the workflow reads.
2. Files are copied and shared; GitHub stores them encrypted.
3. The run stops before login, with the missing name.

</details>

**Done when:** `gh secret list` shows the three names.

### Stage 2.2: The five variables

**Goal:** `CAPSTONE_ROOT`, `AZ_RESOURCE_GROUP`, `ACR_NAME`, `API_APP_NAME` and `WEB_APP_NAME` exist as GitHub variables, with values from p17's `01-env.sh` for the four platform names and the folder from the repo root for `CAPSTONE_ROOT`.

**Files the learner creates or edits:** none in the repo.

**Reference:** `code/README.md`, "GitHub settings (names only)" (names and source), `code/.env.example:9-16` (names only), `code/.github/workflows/deploy.yml:33-39` (how each is read), `:80-84` (pre-flight check).

**Concepts to look up:** `${{ vars.NAME }}`, GitHub variables versus secrets, `gh variable list` (read-only; verify flags with `--help`).

**Concept questions before coding:**
1. Why are these variables and not secrets?
2. What happens if `API_APP_NAME` names the wrong app?
3. Why is `CAPSTONE_ROOT` a variable and not written in the YAML?

<details><summary>Answer key (tutor only)</summary>

1. They are names, not credentials. Anyone with read access to the repository could see them anyway (`code/README.md`, "not secret" in the table).
2. The update step changes the wrong app, or the smoke test fails on a missing app. The run shows the error in its diagnostics.
3. The folder moves when the repository layout changes. One variable is one place to fix (DESIGN D10).

</details>

**Pseudocode:**
1. Read the four platform values from p17's `code/deploy/01-env.sh` (the lines for `RG_NAME`, `ACR_NAME`, `API_APP`, `WEB_APP`).
2. Add each as a GitHub variable. Use the workflow's name on the left: `API_APP_NAME` takes the value of `API_APP`.
3. Add `CAPSTONE_ROOT` with the folder, from the repo root, that contains the p15 and p17 folders.
4. Check the names against `deploy.yml:33-39`.

**Learner writes:** the five variables in GitHub.

**Review checklist (tutor):**
1. `API_APP_NAME` takes `API_APP`, and `WEB_APP_NAME` takes `WEB_APP`.
2. `AZ_RESOURCE_GROUP` takes `RG_NAME`.
3. `CAPSTONE_ROOT` contains both `p15-inventory-start-here` and `p17-inventory-deploy-by-hand`, and it is not a placeholder.
4. No value is a placeholder.

**Common mistakes:**
- Using `API_APP` as the variable name. The workflow reads `API_APP_NAME` (`deploy.yml:36` and `:83`).
- Copying the placeholder values from `.env.example`.
- Typing `CAPSTONE_ROOT` with a trailing slash. Then the paths become `folder//p15...`. Check with the pre-flight folder check.

**Verify:** `gh variable list` (read-only) shows the five names. Pass: the names and values match p17's names file, and the pre-flight step (stage 4.1) prints "All names are set".
Teardown: no Azure change in this stage.

**Known reference issues:** none.

**Recall questions after the stage:**
1. Why are the names not in the YAML?
2. Which file holds the platform values?
3. What is the test for "no IDs and no project folder in the files"?

<details><summary>Answer points (tutor only)</summary>

1. The same file works for any environment.
2. p17 `code/deploy/01-env.sh`.
3. `test_no_literal_azure_ids_appear_in_the_workflow_files` and `test_no_hard_coded_capstone_folder_in_the_workflows`.

</details>

**Done when:** `gh variable list` shows the five names with the expected values.

**Phase 2 end (tutor):**

- **Evidence Ledger prompt:** Ask the learner to report **Ran & Passed** (`gh secret list` and `gh variable list` output, names only), **Read statically** (the reference lines checked), **Untested** (the pre-flight step's real behaviour with a missing name, which stage 4.1 covers).

**Interview questions** (the four questions are visible; the hints are collapsed):

1. Why are the Azure IDs secrets when they are not passwords?
   <details><summary>Answer hint</summary>

   They are identifiers; keeping them secret limits attack surface.

   </details>

2. Why are the platform names variables?
   <details><summary>Answer hint</summary>

   They are names, not credentials, and they should change with the environment.

   </details>

3. What does log masking in the logs not protect against?
   <details><summary>Answer hint</summary>

   Transformed or split values can leak.

   </details>

4. Where should a new secret value go, and where should it never go?
   <details><summary>Answer hint</summary>

   GitHub secrets or Key Vault; never a file or a chat.

   </details>

## Phase 3: Offline workflow tests (extra)

Delivers: a test file that reads both workflows with PyYAML and checks their rules. Done when: 10 test cases pass with no network, and the tests for the files you have so far are not skipped.

### Stage 3.1: Test helpers

**Goal:** the learner writes the module header, the paths, the GUID pattern, the project-folder constant, the configuration name list, and the helpers `text`, `load`, `triggers`, `all_steps`, `login_steps`.

**Files the learner creates or edits:** `code/tests/test_workflows.py` (the top part), `code/requirements.txt`.

**Reference:** `code/tests/test_workflows.py:1-8` (docstring), `:10-16` (imports), `:20` (`WORKFLOWS`), `:21` (`GUID`), `:22` (`CAPSTONE_FOLDER`), `:23-24` (`CONFIG_NAMES`), `:26-31` (`text`, skips when the file is missing), `:33-34` (`load`), `:37-38` (`triggers`), `:41-42` (`all_steps`), `:45-46` (`login_steps`). `code/requirements.txt:1-3`.

**Concepts to look up:** `Path(__file__).resolve().parents[1]`, `yaml.safe_load`, `re.compile`, `str.startswith`, `doc["on"] if "on" in doc else doc[True]`, `from __future__ import annotations`, `pytest.skip`.

**Concept questions before coding:**
1. Why is `parents[1]` the right count from `code/tests/`?
2. Why does `triggers()` check two keys?
3. Why does `text()` call `pytest.skip` instead of raising an error?

<details><summary>Answer key (tutor only)</summary>

1. `parents[0]` is `tests/`, `parents[1]` is `code/`. The workflows live under `code/.github/workflows` (`test_workflows.py:19`).
2. PyYAML parses the bare `on` as `True` (YAML 1.1). The check accepts both (`test_workflows.py:3-4`).
3. A missing workflow file belongs to a later phase. A skip keeps the earlier phases green, and the skip message names the file.

</details>

**Pseudocode:**
1. Write the module docstring: PyYAML parses, no network, phase order.
2. Import `re`, `Path`, `Any`, `pytest`, `yaml`.
3. Set `WORKFLOWS` to the `.github/workflows` folder under `code/`.
4. Compile the GUID pattern: eight, four, four, four, twelve hex digits.
5. Set `CAPSTONE_FOLDER` to the project folder name that must never appear in a workflow file, and `CONFIG_NAMES` to the eight setting names.
6. Write `text(name)` that returns the file text, or skips if the file is missing.
7. Write `load(name)` that calls `yaml.safe_load` on `text(name)`.
8. Write `triggers(doc)` that returns the value under `on`, or under `True`.
9. Write `all_steps(doc)` and `login_steps(doc)` that flatten the steps.

**Learner writes:**
- `requirements.txt` with `pyyaml>=6.0` and `pytest>=8.0`.
- The docstring, imports, constants.
- `text`, `load`, `triggers`, `all_steps`, `login_steps`.

**Review checklist (tutor):**
1. `WORKFLOWS` ends in `.github/workflows` under `code/`.
2. `triggers` handles both keys.
3. `all_steps` iterates every job's `steps`.
4. `text` and `load` use `encoding="utf-8"`.

**Common mistakes:**
- `parents[2]`, which points above `code/`. Files are not found.
- `doc["on"]` only. Fails with a `KeyError: 'on'` (PHASES troubleshooting table).
- Forgetting `safe_load` and using `load` without a Loader. Newer PyYAML requires a Loader.

**Verify:** from the learner's `code/` folder, run `python -m pytest -q --collect-only` (collects, runs nothing). It should report collected tests once the tests exist (stage 3.2).
Teardown: no Azure change. Offline only.

**Known reference issues:** the offline tests were never run (`code/README.md`, "Verify on first install", item 1). Treat the first run as the test of the tests.

**Recall questions after the stage:**
1. Why a regular expression for GUIDs?
2. Why `safe_load`?
3. What does `Path(__file__)` make reliable?

<details><summary>Answer points (tutor only)</summary>

1. Pattern search over the raw text, independent of YAML.
2. Safe parsing of untrusted or shared files.
3. The location of the file, not the shell's folder.

</details>

**Done when:** the module imports and the helpers exist (collect shows no import error).

### Stage 3.2: The eight phase-3 test functions

**Goal:** the learner writes the eight test functions for the base rules, and 10 cases pass (`parse` and `GUID` are parametrized over two files each).

**Files the learner creates or edits:** `code/tests/test_workflows.py` (the test functions).

**Reference:** `code/tests/test_workflows.py:52-53` (parse, parametrized), `:60` (push to main), `:64` (deploy OIDC), `:68` (login secret names), `:78` (destroy manual and confirm), `:86` (destroy OIDC), `:90` (destroy confirm before login and delete), `:100-101` (no GUIDs, parametrized).

**Concepts to look up:** `@pytest.mark.parametrize`, `assert`, `next(i for i, s in enumerate(steps) if ...)`, `str(step.get("uses", ""))`, `re.search`, `is True`.

**Concept questions before coding:**
1. How many test cases does the file produce at the end of phase 3, and how?
2. Why does the destroy-order test compare two indexes?

<details><summary>Answer key (tutor only)</summary>

1. Eight functions in phase 3. Two are parametrized over two files each, so 10 cases. The total becomes 18 at the end of phase 5 (DESIGN section 10).
2. It proves the confirm check and the login come before the delete (`test_workflows.py:89-97`).

</details>

**Pseudocode:**
1. Parse test: parametrize over `deploy.yml` and `destroy.yml`; assert a name and jobs exist.
2. Deploy tests: trigger branch is `main`; `id-token` is `write`; one login step with the three secret references.
3. Destroy tests: `workflow_dispatch` present with `confirm` required; `id-token` is `write`; the first step reads `CONFIRM` from `env`; the login index is before the delete index.
4. GUID test: parametrize over both files; the regex finds nothing.

**Learner writes:** the eight test functions with the same names as the reference, in order.

**Review checklist (tutor):**
1. Ten cases when run in phase 3: parse 2, GUID 2, others 6.
2. The destroy test uses `triggers(doc)`, not `doc["on"]`.
3. Each test reads files only. No `az`, no network.
4. The login test asserts exactly one login step.

**Common mistakes:**
- `doc["on"]` in a new test. Fails with a `KeyError` on the boolean key.
- `steps[0]` assumed to be the confirm step in a file that changed.
- `is True` on a value that is a string. Compare the actual YAML type.

**Verify:** from the learner's `code/` folder, `python -m pytest -q -k "not paths and not dispatch and not configuration and not smoke and not diagnostics and not hard_coded and not identity"` prints `10 passed`. These are the phase-3 cases. The full file has 18 cases once phases 4 and 5 are done. The tests make no network call.
Teardown: no Azure change.

**Known reference issues:** the reference tests were never run. The count of 10 for phase 3 is from reading, not from a run (`code/README.md`, "Verify on first install", item 1).

**Recall questions after the stage:**
1. Why parametrize?
2. What does the GUID test catch?
3. Why does the destroy-order test matter?

<details><summary>Answer points (tutor only)</summary>

1. One test body, many inputs.
2. Literal IDs in committed files.
3. It enforces the safety gate in code.

</details>

**Done when:** the scoped command in Verify prints `10 passed` with no skips.

**Phase 3 end (tutor):**

- **Evidence Ledger prompt:** Ask the learner to report **Ran & Passed** (the `pytest` output, `10 passed`), **Read statically** (the reference tests), **Untested** (the tests on a YAML the learner edited wrongly; try one broken key on a branch copy).

**Interview questions** (the four questions are visible; the hints are collapsed):

1. Why test workflow files offline?
   <details><summary>Answer hint</summary>

   Fast, no network, catches config mistakes before a push.

   </details>

2. What does the GUID test catch, and what does it miss?
   <details><summary>Answer hint</summary>

   Literal IDs in files; it misses wrong but valid values.

   </details>

3. Why parametrize the tests?
   <details><summary>Answer hint</summary>

   One body, many files.

   </details>

4. What is the risk of a test that only checks key names?
   <details><summary>Answer hint</summary>

   It passes a workflow that does the wrong thing with the right keys.

   </details>

## Phase 4: Deploy on push (extra)

Delivers: a push to `main` that changes app code runs the offline tests, builds and pushes and updates both apps, smoke-tests the web page, checks the private API's revision, and writes a summary. A failure prints diagnostics. The run can also be started by hand. Done when: the `deploy-inventory` run is green, both smoke lines show HTTP 200, a docs-only push starts no run, and 17 tests pass.

### Stage 4.1: Trigger, paths, dispatch, permissions, concurrency, pre-flight and login

**Goal:** the learner's `deploy.yml` has the trigger with the paths filter and `workflow_dispatch`, the minimal permissions, the concurrency lock, the env block with `CAPSTONE_ROOT`, the pre-flight check, and the OIDC login step.

**Files the learner creates or edits:** `code/.github/workflows/deploy.yml` in the learner folder, then copied to `<repo root>/.github/workflows/deploy.yml`.

**Reference:** `code/.github/workflows/deploy.yml:11-30` (name, trigger with paths 18-21, permissions 24-26, concurrency 28-30), `:32-39` (env), `:66-72` (the deploy job and its checkout; the test job above it is stage 7.1), `:75-101` (pre-flight), `:103-108` (login). `code/README.md`, "Important" section (the root variable and the trigger paths).

**Concepts to look up:** `on: push: branches: [main]`, `on.push.paths` and glob patterns (`**`), `workflow_dispatch`, `permissions`, `concurrency: group, cancel-in-progress`, `env:` with `${{ vars.* }}`, `${!name}` indirect expansion in bash, `[ -z ]` and `[ -d ]`, `::error::`, `timeout-minutes`, `actions/checkout@v4`, `azure/login@v2`.

**Concept questions before coding:**
1. Why can't the `paths:` filter read `vars.CAPSTONE_ROOT`?
2. What does `${!name}` expand to in the pre-flight loop?

<details><summary>Answer key (tutor only)</summary>

1. GitHub reads the `on` filters from the file before any job runs, and `on` filters take no expressions. That is why the project folder names are literal in the paths and the root folder is a variable (`deploy.yml:18-21`, DESIGN N7).
2. The value of the variable whose name is stored in `name`. `${!name}` with `name=ACR_NAME` expands to the value of `ACR_NAME`. The loop prints only the name when the value is empty (`deploy.yml:88-93`).

</details>

**Pseudocode:**
1. Name the workflow `deploy-inventory`.
2. Trigger on push to `main`, with a `paths:` list of the two app folders and the workflow file, and add `workflow_dispatch`.
3. Set top-level permissions to `contents: read` and `id-token: write`.
4. Set the concurrency group `inventory-deploy` and `cancel-in-progress: false`.
5. Set env values from the variables, and build `APP_CONTEXT` and `DOCKER_DIR` from `CAPSTONE_ROOT`.
6. Write one job with `runs-on`, `timeout-minutes`, checkout, the pre-flight step, and the login step with the three secrets.
7. In the pre-flight step, loop over the eight names and print the name of each empty one. Then check that both folders exist.

**Learner writes:** in the learner folder copy, rewrite the top of `deploy.yml` down to the login step from the pseudocode, then compare each block with the reference lines. Refresh the repo-root copy when the stage passes.

**Review checklist (tutor):**
1. The trigger is `push` on `main` with paths, plus `workflow_dispatch`. Not `pull_request`, and not every branch.
2. Permissions are exactly the two, at the top.
3. The concurrency group is `inventory-deploy`, matching destroy.
4. The pre-flight step runs before login and prints names, never values.
5. `APP_CONTEXT` and `DOCKER_DIR` are built from `CAPSTONE_ROOT`, and no file contains the root folder name (`test_no_hard_coded_capstone_folder_in_the_workflows`).

**Common mistakes:**
- `paths: ["${{ vars.CAPSTONE_ROOT }}/..."]`. Expressions are not read in `on`.
- `$name` instead of `${!name}`. It expands to the name, so the check never fails.
- The pre-flight step placed before checkout. The folder check then fails, because the repository is not on the runner yet.

**Verify:** `python -c "import yaml; d=yaml.safe_load(open('.github/workflows/deploy.yml')); print(d.get('on', d.get(True))['push']['paths'])"` prints the two folder patterns and the workflow path. Parsing only. Then `python -m pytest -q -k "paths or dispatch or configuration or hard_coded"` in `code/` passes the four stage-4.1 tests. The smoke and diagnostics tests belong to stage 4.3 and may fail until then; read the failure names, they say which block is missing.
Teardown: a parse check changes nothing. End the session with `bash code/deploy/99-teardown.sh` in the p17 folder if its group is up.

**Known reference issues:** the paths filter names the p15 and p17 folders. If the learner renames them, change `deploy.yml:18-21` too.

**Recall questions after the stage:**
1. What does the concurrency group do with a second push?
2. Why `timeout-minutes: 30`?
3. Why does a docs-only push start no run?

<details><summary>Answer points (tutor only)</summary>

1. Queues behind the first.
2. Bounds the run cost and hangs.
3. None of the changed files matches a path in the trigger.

</details>

**Done when:** the YAML parses, the learner can name each block, and the pre-flight step fails with a named missing setting when a test copy is run with one variable blank (the learner describes it, does not need to run it).

### Stage 4.2: Build, push and update the two apps

**Goal:** the learner's job builds both images with the SHA tag, pushes them, and updates both apps with the new image.

**Files the learner creates or edits:** `<repo root>/.github/workflows/deploy.yml` (the steps after the login).

**Reference:** `code/.github/workflows/deploy.yml:110-121` (build and push), `:123-126` (API update), `:128-129` (web update). Read the Dockerfiles at `<CAPSTONE_ROOT>/p17-inventory-deploy-by-hand/code/deploy/docker/Dockerfile.api` and `Dockerfile.web`.

**Concepts to look up:** `az acr login --name`, `az acr show --query loginServer -o tsv`, `docker build --platform linux/amd64 -f <Dockerfile> -t <tag> <context>`, `docker push`, `$GITHUB_SHA`, `$GITHUB_ENV`, `az extension add --name containerapp --upgrade --yes`, `az containerapp update --image`.

**Concept questions before coding:**
1. Why tag with the commit SHA and not `latest`?
2. Why update with `--image` only?

<details><summary>Answer key (tutor only)</summary>

1. `latest` moves, so a rollback is unclear. A SHA is exactly one commit (DESIGN D3).
2. The platform configuration stays as p17 created it. Only the image changes (DESIGN D4, ADR-003).

</details>

**Pseudocode:**
1. Log in to the registry and read the login server.
2. Build the api image with the SHA tag and `--platform linux/amd64`, using `$DOCKER_DIR` and `$APP_CONTEXT`. Build the web image the same way.
3. Push both. Write both image names into `GITHUB_ENV`.
4. Add the containerapp extension. Update the api app with `--image "$API_IMAGE"`.
5. Update the web app with `--image "$WEB_IMAGE"`.

**Learner writes:** the build, push and update steps.

**Review checklist (tutor):**
1. Tags are `$GITHUB_SHA`, not `latest`.
2. Both builds use `--platform linux/amd64`.
3. Both updates use `--image` only.
4. No value is echoed except image names.

**Common mistakes:**
- `API_IMAGE` used in a later step without writing `GITHUB_ENV`. The variable is empty.
- The update on the wrong app (`API_APP` versus `WEB_APP`). Point at `deploy.yml:126` and `:129`.
- The web image built from the API Dockerfile. Point at `deploy.yml:117`.

**Verify:** `python -m pytest -q` in `code/` still passes the phase 3 tests. For the live check, push a change under the p15 folder on `main` (the learner's own copy). Open the run. Then `az containerapp revision list --name "$API_APP" --resource-group "$AZ_RESOURCE_GROUP" -o table` shows a new active revision.
Teardown: a deploy keeps live apps running. End the session with the teardown rule at the top.

**Known reference issues:** the reference never ran. The two `GITHUB_ENV` values are read later by the smoke test and the summary (stage 4.3), so they are not dead values.

**Recall questions after the stage:**
1. What does a revision represent?
2. Why build each image for `linux/amd64`?
3. What does a changed image do to the platform config?

<details><summary>Answer points (tutor only)</summary>

1. The unit of rollback and of traffic.
2. A build on a different architecture can fail to start on the platform.
3. Only the image changes.

</details>

**Done when:** the run is green up to the update steps, and the learner has recorded the revision name.

### Stage 4.3: Smoke tests, summary and diagnostics

**Goal:** the learner's workflow smoke-tests the web page with a retry loop, checks that the private API's new revision is Provisioned and has no public address, writes a summary, and prints diagnostics only when an earlier step failed. The workflow does not call the API's `/health` from GitHub: the API has internal ingress (p17 ADR-004), so the runner cannot reach it.

**Files the learner creates or edits:** `<repo root>/.github/workflows/deploy.yml` (the last four steps). `code/tests/test_workflows.py` (the smoke test and diagnostics tests, if the learner changes them).

**Reference:** `code/.github/workflows/deploy.yml:131-145` (web smoke test, 20 attempts), `:147-167` (API revision check, added in the 27 Nov pass), `:169-178` (summary), `:197-219` (diagnostics). `code/tests/test_workflows.py:107` (smoke test: checks the web page and `provisioningState`, and no `/health`), `:138` (diagnostics), `:147` (no hard-coded folder).

**Concepts to look up:** a bash function with `local`, `seq`, `curl -s -o /dev/null -w '%{http_code}' --max-time 10`, `|| true` inside `$()`, `GITHUB_ENV`, `$GITHUB_STEP_SUMMARY`, `${GITHUB_SHA::7}`, `if: failure()`, `::group::` and `::endgroup::`, `set +e`, `exit 0`.

**Concept questions before coding:**
1. Why is `|| true` needed after the `curl` command substitution?
2. Why does the diagnostics step end with `exit 0`?

<details><summary>Answer key (tutor only)</summary>

1. `curl` exits non-zero when the connection fails, and under the step's `-e` setting that would stop the step at once. `-w` has already printed `000`, so `|| true` lets the loop retry.
2. The step must not change the run's result. The earlier failed step keeps the run red. `exit 0` stops the diagnostics from adding a second, confusing failure.

</details>

**Pseudocode:**
1. Read the web FQDN with `az containerapp show --query properties.configuration.ingress.fqdn -o tsv` and write it to `GITHUB_ENV` (`deploy.yml:133-134`).
2. Loop 20 times, 15 seconds apart: `curl` the web page with `-w '%{http_code}'` and `|| true`. Exit 0 on 200. After the loop, print `::error::` and exit 1 (`:135-144`).
3. API check: read `properties.configuration.ingress.external`. It must be `false`, or exit 1 with a message that names p17 ADR-004 (`:152-158`).
4. API check, continued: loop 20 times, 15 seconds apart, reading `provisioningState` of the active revision. `Provisioned` exits 0 (`:157-166`). Do not call `/health`.
5. Summary step: append the web URL, the API line, the short commit and both image names to `$GITHUB_STEP_SUMMARY` with `>>` (`:169-178`).
6. Diagnostics step: `if: failure()`. Log in state, image tags with `az acr repository show-tags`, then for each app its state, revisions, replicas and the last 80 log lines, each in a `::group::`. End with `exit 0` (`:197-219`).

**Learner writes:** the four steps (the web loop, the API check, the summary, the diagnostics), in the learner's own words, then compared with the reference.

**Review checklist (tutor):**
1. The web loop and the API check each exit 1 when they fail. Neither calls the API over HTTP.
2. The FQDN is written to `GITHUB_ENV` and read by the summary.
3. The summary appends with `>>`, not `>`.
4. The diagnostics step uses `if: failure()` exactly, not `always()`.
5. The diagnostics step never prints a secret, and every query is best effort.

**Common mistakes:**
- `if: always()` on diagnostics. It runs on green runs too, and clutters the log.
- `exit 1` inside the function. It ends the step the same way, but the learner should use `return` so the caller decides.
- The summary written with `>` instead of `>>`, which erases earlier output.

**Verify:** `python -m pytest -q -k "not identity and not environment and not needs and not installs and not announcement"` in `code/` prints 17 passed (phase 4 complete; the identity test belongs to phase 5, and the four phase 7 tests are deselected). The full file prints 22 passed. On `main`, a green run shows the web line "answered HTTP 200" and the API line "Provisioned", and the summary box. A red run (phase 6 exercise a) shows the diagnostics groups.
Teardown: the smoke tests change nothing. End with the teardown rule at the top.

**Known reference issues:** `az containerapp logs show --tail` and `az acr repository show-tags --orderby` are not checked against the CLI in this review (`code/README.md`, "Verify on first install", items 2 and 3). The API check reads `provisioningState` and `ingress.external`, not a health probe, because a revision scaled to zero reports no health state. The worst-case smoke window is about 8 minutes, not 5 (DESIGN F4). The 27 Nov pass removed the `/health` call; an older copy of the file still has it, and it fails on every run.

**Recall questions after the stage:**
1. What does a green smoke test not prove?
2. Why does the diagnostics step run only on failure?
3. Why does the workflow check the API by revision and not by URL?

<details><summary>Answer points (tutor only)</summary>

1. The web line proves the page loads. The API line proves a revision was provisioned and that the API has no public address (DESIGN section 13, question 4 for the health question).
2. Evidence on red, quiet on green.
3. The API has internal ingress (p17 ADR-004). A health URL on it does not resolve from GitHub, so the check would fail every run.

</details>

**Done when:** the run is green, the web line prints HTTP 200, the API line prints Provisioned, the summary box shows the web URL, and the learner has recorded the run link. The scoped command reports 17 passed.

**Phase 4 end (tutor):**

- **Evidence Ledger prompt:** Ask the learner to report **Ran & Passed** (the green run link, the two HTTP 200 lines, the `pytest` count), **Read statically** (the reference lines for the diagnostics commands), **Untested** (a red run and its diagnostics, a docs-only push that starts nothing, two quick pushes that queue).

**Interview questions** (the four questions are visible; the hints are collapsed):

1. What does concurrency protect, and what does it not protect?
   <details><summary>Answer hint</summary>

   Overlapping deploys and cut-off deploys. It does not stop a bad image from reaching live.

   </details>

2. Why tag with the SHA, and what does the tag give you during an incident?
   <details><summary>Answer hint</summary>

   One commit per image, a clean rollback target, and the run that built it.

   </details>

3. Why does a paths filter help, and what can it hide?
   <details><summary>Answer hint</summary>

   It saves runs. It hides a change that affects the image but is outside the paths (for example a shared file in another folder).

   </details>

4. What is the difference between CI and CD in this workflow?
   <details><summary>Answer hint</summary>

   CI checks changes (here, the smoke test and the offline tests); CD puts the build in an environment.

   </details>

## Phase 5: Destroy with a typed confirm and identity cleanup (extra)

Delivers: a manual destroy that fails on a wrong word before any login, deletes the group with retries on the right word, and removes the Entra identity last unless `keep_entra_app` is ticked. Done when: the wrong-word run fails at step 1, the right-word run deletes a throwaway group, a throwaway identity is gone, and 18 tests pass.

### Stage 5.1: Confirm check and login

**Goal:** `destroy.yml` has the manual trigger with a required `confirm` input and a `keep_entra_app` input (default off), the check step that reads `confirm` through `env:`, and the login step after the check.

**Files the learner creates or edits:** `<repo root>/.github/workflows/destroy.yml` (the learner's copy).

**Reference:** `code/.github/workflows/destroy.yml:5-18` (name, trigger and inputs), `:20-22` (permissions), `:24-26` (concurrency), `:35` (environment), `:37-44` (check), `:46-51` (login).

**Concepts to look up:** `workflow_dispatch`, `inputs:` with `description`, `required`, `type: string`, `type: boolean` and `default`, `${{ inputs.confirm }}`, `env:`, `::error::`, `exit 1`.

**Concept questions before coding:**
1. Why does the check run before the login?
2. Why is the typed word read through `env:`?

<details><summary>Answer key (tutor only)</summary>

1. A wrong word must not cause any Azure call (DESIGN F5).
2. The text stays data. Pasting it into the script allows script injection (DESIGN section 8).

</details>

**Pseudocode:**
1. Name the workflow `destroy-inventory`. Trigger only on `workflow_dispatch` with the `confirm` input, required, type string, and the `keep_entra_app` input, boolean, default false.
2. Set the same minimal permissions as deploy.
3. Set the concurrency group to `inventory-deploy` with `cancel-in-progress: false`.
4. Add a first step with `env:` mapping `CONFIRM` to the input. In `run:`, compare `$CONFIRM` with `destroy`. On mismatch, print an `::error::` message that says nothing was deleted, and `exit 1`.
5. Add the OIDC login step after it.

**Learner writes:** the destroy workflow up to the login step.

**Review checklist (tutor):**
1. The trigger is `workflow_dispatch` only.
2. `confirm` is required, and `keep_entra_app` defaults to false.
3. The check reads `$CONFIRM`, set from `env:`, and the comparison is exact.
4. The check step is index 0 and the login comes after it.
5. The concurrency group is the same as deploy's.

**Common mistakes:**
- `${{ inputs.confirm }}` inside the `run:` block. Point at `destroy.yml:38-39`.
- A case-insensitive or trimmed comparison. The reference expects exactly `destroy`.
- The workflow missing from "Run workflow" because it is not on the default branch (PHASES troubleshooting table).

**Verify:** `python -m pytest -q` in `code/` shows `test_destroy_checks_the_confirmation_before_login_and_delete` passing. The learner can name the step order: check, login, delete, identity, verify.
Teardown: parsing changes nothing. Use the teardown rule at the top if the group is up.

**Known reference issues:** `destroy.yml:23-25` shares the deploy group. A destroy waits for a deploy and cannot race it (intended).

**Recall questions after the stage:**
1. What does a wrong word do?
2. Why is the trigger manual?
3. Why the same concurrency group?

<details><summary>Answer points (tutor only)</summary>

1. Fails before any Azure call.
2. An accidental push cannot delete the group.
3. A destroy during a deploy leaves a half-built environment (DESIGN section 13, question 3).

</details>

**Done when:** the learner can name the order check, login, delete, identity, verify, and the YAML parses.

### Stage 5.2: Delete the group with retries

**Goal:** the delete step skips when the group is already gone, retries up to three times with a 60-second gap, and fails with a clear message when all attempts fail.

**Files the learner creates or edits:** `<repo root>/.github/workflows/destroy.yml` (the delete step).

**Reference:** `code/.github/workflows/destroy.yml:53-68` (delete with retries). `code/.github/workflows/destroy.yml:70-96` is the next stage.

**Concepts to look up:** `az group exists --name`, `az group delete --name --yes` (waits until Azure finishes), `for attempt in 1 2 3`, `if az ...; then`, `exit 0` inside a loop, `::warning::`.

**Concept questions before coding:**
1. Why check `az group exists` before the delete?
2. Why retry, and why wait between attempts?

<details><summary>Answer key (tutor only)</summary>

1. A run that is repeated after a partial success should not fail on a group that is already gone.
2. Azure sometimes still holds a resource, such as a network card, for a short time. A pause lets it release (DESIGN section 9, failure row).

</details>

**Pseudocode:**
1. If `az group exists` prints `false`, print "already gone" and exit 0.
2. Loop over attempts 1 to 3. On success, print the attempt number and exit 0.
3. On failure, print a `::warning::`, sleep 60 seconds, and try again.
4. After the last attempt, print `::error::` and exit 1.

**Learner writes:** the delete step.

**Review checklist (tutor):**
1. The delete comes after the login and the check.
2. `--yes` is present.
3. The group name comes from `env` (`AZ_RESOURCE_GROUP`), not a hard-coded name.
4. The learner knows the error message says nothing about the cause, only that it failed three times.

**Common mistakes:**
- Running the right word on the main group before phases 6 and 7. The apps are gone.
- Assuming a deleted group returns at once. Azure deletes in the background, and `--yes` waits for it.
- A retry loop that does not exit on success, so it deletes three times.

**Verify:** `python -m pytest -q` in `code/` still passes `test_destroy_checks_the_confirmation_before_login_and_delete`. The learner can explain each of the three attempts in the log.
Teardown: this stage is part of the throwaway destroy in stage 5.3.

**Known reference issues:** the retry count and the 60-second gap are design choices, not measured values.

**Recall questions after the stage:**
1. Why is the check for an existing group first?
2. What does the retry protect against?
3. How does the run show a final failure?

<details><summary>Answer points (tutor only)</summary>

1. Idempotent reruns.
2. A short delay for release.
3. A red run with the error annotation.

</details>

**Done when:** the learner can explain the three paths: already gone, success, and failure after three attempts.

### Stage 5.3: Delete the Entra identity and verify

**Goal:** unless `keep_entra_app` is ticked (the default is to delete), the run deletes the federated credential, the service principal and the app registration, in that order. An `if: always()` step then writes what is left to the run summary.

**Files the learner creates or edits:** `<repo root>/.github/workflows/destroy.yml` (the identity step and the verify step). `code/tests/test_workflows.py` (`test_destroy_deletes_the_entra_identity_after_the_group_by_default_and_keep_flag_opts_out`) if the learner adds it.

**Reference:** `code/.github/workflows/destroy.yml:70-96` (identity, with the Graph note at `:77-79`), `:98-115` (verify). `code/tests/test_workflows.py:153` (`test_destroy_deletes_the_entra_identity_after_the_group_by_default_and_keep_flag_opts_out`). `code/README.md`, "Manual identity cleanup" (the fallback by hand) and "Permissions needed for the identity cleanup".

**Concepts to look up:** `az ad app list --filter "appId eq '<client ID>'" --query "[0].id" -o tsv` (object ID; empty when the app is already gone), `az ad app federated-credential list --id --query "[].name" -o tsv`, `az ad app federated-credential delete --id --federated-credential-id`, `az ad sp show`, `az ad sp delete --id`, `az ad app delete --id`, `if: ${{ !inputs.keep_entra_app }}`, `if: always()`, `$GITHUB_STEP_SUMMARY`. Verify flags with `--help`.

**Concept questions before coding:**
1. Why delete the federated credential, then the service principal, then the app?
2. Why does the verification step use `if: always()`?

<details><summary>Answer key (tutor only)</summary>

1. Each object depends on the one before. Deleting the app would remove the credential and the service principal too, but deleting them one by one shows which object failed, and a failure leaves the rest visible.
2. A failed identity step must still show what is left. Without `always()`, the list would be skipped on the very run that needs it.

</details>

**Pseudocode:**
1. Unless `keep_entra_app` is true, read the object ID of the app from its client ID with `az ad app list --filter`. An empty answer means the app is already gone: print that and exit 0.
2. List the federated credential names. Delete each one with the object ID.
3. If the service principal exists, delete it.
4. Delete the app registration with the object ID.
5. Verify step, `if: always()`: write the resource group state to the summary. If `keep_entra_app` is false, also write whether the app and the service principal still show up, and add the recycle-bin note and the Key Vault note.

**Learner writes:** the identity step and the verify step.

**Review checklist (tutor):**
1. The identity step runs after the group delete (`test_destroy_deletes_the_entra_identity_after_the_group_by_default_and_keep_flag_opts_out`).
2. The condition is `${{ !inputs.keep_entra_app }}`, and `keep_entra_app` defaults to false, so the identity is deleted by default.
3. The order is credential, service principal, app.
4. The verify step runs with `always()`, and writes to `$GITHUB_STEP_SUMMARY`.
5. Role assignments are removed before the service principal (see `code/README.md`, manual cleanup). The automated step relies on Azure removing them with the principal. Check this on the throwaway app.

**Common mistakes:**
- Deleting the app first. The credential and the principal stay behind as orphans, and the learner cannot see which one failed.
- `if: always()` missing on verify. A failed identity step then hides the list.
- Running destroy with `keep_entra_app` unticked on the real environment before the end of the course. The next deploy's login then fails until setup B is repeated (PHASES phase gates).

**Verify:** on a throwaway app registration (not the real one), run destroy with the right word and `keep_entra_app` unticked (the default). Then `az ad app show --id "<client ID>"` gives an error that the app does not exist. `python -m pytest -q -k "not environment and not needs and not installs and not announcement"` in `code/` prints 18 passed (the full file prints 22). If the Graph permission is missing, the identity step fails, and the manual steps in `code/README.md` finish the job.
Teardown: this stage is the teardown for the identity. Confirm with the verify list.

**Known reference issues:** the identity step needs a Graph directory permission with admin consent for the identity that runs destroy (`code/README.md`). Not verified in a tenant. `az ad app federated-credential` flags are not checked against the CLI (`code/README.md`, "Verify on first install", item 2). Key Vault soft-delete may keep the name until purged.

**Recall questions after the stage:**
1. What is the last thing destroy deletes?
2. Why is the identity deleted by default, and what does `keep_entra_app` protect?
3. What does the verify list show when the identity step fails?

<details><summary>Answer points (tutor only)</summary>

1. The app registration, after the resource group and its credential.
2. A finished course leaves no identity behind (the audit finding). `keep_entra_app` keeps it when the next deploy must log in.
3. The remaining objects, so the manual cleanup is exact.

</details>

**Done when:** the throwaway identity is gone and the verify list is written, or the manual steps are done and the learner has recorded which objects were removed by hand.

**Phase 5 end (tutor):**

- **Evidence Ledger prompt:** Ask the learner to report **Ran & Passed** (the wrong-word run failing at step 1 with no login step, the right-word run on the throwaway group, the `pytest` count of 18), **Read statically** (the identity step), **Untested** (the identity step's Graph permission in the real tenant, unless the learner tested it).

**Interview questions** (the four questions are visible; the hints are collapsed):

1. Why is destroy manual?
   <details><summary>Answer hint</summary>

   Deletion is irreversible (DESIGN D7).

   </details>

2. What must a wrong typed word never cause, and where is that enforced?
   <details><summary>Answer hint</summary>

   No Azure call at all. The check step (`destroy.yml:40-44`) exits before the login step.

   </details>

3. Why share the concurrency group with deploy?
   <details><summary>Answer hint</summary>

   A destroy must never race a deploy.

   </details>

4. Why is the identity deletion last, and why is it the default?
   <details><summary>Answer hint</summary>

   The login depends on the identity, so it goes last. It is the default so a finished course leaves nothing behind. `keep_entra_app` keeps it for the next deploy (DESIGN D9).

   </details>

## Phase 6: Day-2 operations (extra)

Delivers: three exercises: a broken web page caught by the smoke test, a rollback to the previous revision, and log reading. Done when: each exercise has a short written result with the run link. (The API's `/health` is no longer checked from GitHub, because the API is private. The web page is the one the runner can break.)

### Stage 6.1: Break the web page on a branch

**Goal:** the web smoke test fails when the web app stops answering, and the learner reverts the change.

**Files the learner creates or edits:** the learner's own copy of the p15 UI in `excersices/Capstone-Practice/` (on a branch), or a wrong `WEB_APP_NAME` variable on a test repository. Do not edit the reference folder.

**Reference:** `code/.github/workflows/deploy.yml:131-145` (web smoke test, 20 attempts). p15 `app/ui.py` (the page the smoke test loads; check the line numbers in p15 before the learner edits).

**Concepts to look up:** `git switch -c`, `git revert`, the `curl --fail` behaviour on a 500 or 404 (the reference uses `-w '%{http_code}'`, which does not fail on its own), `--retry-all-errors`-style retry through a loop.

**Concept questions before coding:**
1. What does the reference smoke test do on a 404, and how is that different from `curl --fail`?
2. Why does the smoke test retry, and when does a retry hide a real failure?

<details><summary>Answer key (tutor only)</summary>

1. The loop reads the code `404`, is not `200`, and retries. After 20 attempts the step fails. `curl --fail` would exit non-zero at once; the reference chose the loop so a cold start is not reported as a failure.
2. Retries cover a cold start (DESIGN section 9). A persistent failure still fails after the last attempt, so a short outage is hidden only if it ends within the retries.

</details>

**Pseudocode:**
1. Create a branch. In the learner's UI copy, change the page so that it fails to start (for example a wrong port in the Dockerfile copy), or set `WEB_APP_NAME` to a test app that does not exist.
2. The deploy runs only on `main` (paths filter and branch filter). To test the broken build without touching `main`, run the smoke loop locally against a test URL, or merge into a test branch that runs the workflow (decide with the learner; DESIGN section 9).
3. Read the smoke step's failure in the Actions log, and the `attempt N for the web page: HTTP ...` lines (`deploy.yml:141`).
4. Revert the change and confirm the next run is green.

**Learner writes:** the one-line break on a branch, then the revert.

**Review checklist (tutor):**
1. The change is on a branch, never on `main`, in the learner's folder.
2. The learner can point at the smoke step's error line and the HTTP status.
3. The revert is a commit, not a force-push.
4. The learner knows the broken build never reached `main`, so no live revision changed.

**Common mistakes:**
- Breaking the web page on `main`. It deploys to live apps.
- Expecting the branch to deploy. The workflow only triggers on `main` (`deploy.yml:15`).
- A retry loop read as a hang. Point at the 15-second sleep and the attempt lines.

**Verify:** the smoke step fails with the `did not return HTTP 200 after 20 attempts` error on the broken build (`deploy.yml:144`), and the revert run is green. Record both run links.
Teardown: the broken build never reached a live revision if you kept it off `main`. End with the teardown rule at the top.

**Known reference issues:** the reference has no branch-based test run; the exercise needs a decision on how the broken build is tested without touching `main` (DESIGN section 9, phase 6 row).

**Recall questions after the stage:**
1. Why does a smoke test catch this?
2. Why revert and not force-push?
3. What does the web smoke test not check?

<details><summary>Answer points (tutor only)</summary>

1. The non-200 status fails the loop.
2. The history keeps the evidence.
3. Liveness only.

</details>

**Done when:** the failing run and the green revert run are both recorded.

### Stage 6.2: Roll back and read the logs

**Goal:** the learner rolls back by activating the previous revision, and finds a deploy's image tag in the logs.

**Files the learner creates or edits:** the learner's notes.

**Reference:** `code/.github/workflows/deploy.yml:114-115` (SHA image tag), `:126` (API update), `:176-177` (summary image lines), `:216` (logs command in diagnostics). DESIGN section 9 (rollback rows) and section 7 (images accumulate).

**Concepts to look up:** `az containerapp revision list --name --resource-group -o table`, `az containerapp revision activate --name --resource-group --revision` (verify flags with `--help`), `az containerapp logs show --name --resource-group --tail 80`, the Actions run log for the build step.

**Concept questions before coding:**
1. What is the unit of rollback here, the commit or the revision?
2. Where in the Actions log do you find the image tag?

<details><summary>Answer key (tutor only)</summary>

1. The revision. A revert commit redeploys through the pipeline; activating a previous revision is faster and needs no build (DESIGN N6).
2. The build step's `docker build -t` line and the summary box show the tag, which is the SHA (`deploy.yml:114-115`, `:176-177`).

</details>

**Pseudocode:**
1. List the API revisions with their names and active flags.
2. Activate the previous revision with `revision activate`.
3. Check the previous revision is Provisioned and Running (`az containerapp revision list`), and load the web page once.
4. Read the failing run's logs with the log command for the app. Find the image tag in the build step.
5. Write the result: which revision, which SHA, which run link.

**Learner writes:** notes only.

**Review checklist (tutor):**
1. The learner lists revisions before activating.
2. The learner confirms the active revision after the rollback.
3. The learner states the difference between rollback by revision and rollback by revert.
4. The learner says which app (API or web) was rolled back, and why that app.

**Common mistakes:**
- Activating a revision whose image was deleted from the registry.
- Reading the wrong app's logs (API versus web).
- Treating the SHA in the tag as the revision name. They differ.

**Verify:** `az containerapp revision list --name "$API_APP" --resource-group "$AZ_RESOURCE_GROUP" -o table` shows the active flag on the revision you chose.
Teardown: the rollback changes live traffic. End with the teardown rule at the top.

**Known reference issues:** the `revision activate` and `logs show` flags are not checked against the CLI in this review. Use `--help` first (`code/README.md`, "Verify on first install", item 3).

**Recall questions after the stage:**
1. When is rollback by revision better than revert?
2. Where is the image tag recorded?
3. What must stay true for a rollback?

<details><summary>Answer points (tutor only)</summary>

1. Speed, no build time.
2. Build log, the summary, and the revision's image.
3. The image is kept in ACR (DESIGN section 7 says images accumulate).

</details>

**Done when:** the learner has activated a previous revision, confirmed the web page loads, and recorded the image tag.

**Phase 6 end (tutor):**

- **Evidence Ledger prompt:** Ask the learner to report **Ran & Passed** (the failing run link, the green revert run link, the revision list output), **Read statically** (the smoke step and the diagnostics commands), **Untested** (a rollback that activates a revision whose image was removed from the registry).

**Interview questions** (the four questions are visible; the hints are collapsed):

1. What is the unit of rollback?
   <details><summary>Answer hint</summary>

   The revision; the old image must still exist.

   </details>

2. What does the revision's `provisioningState` check, and what does a Healthy probe check? Name the difference.
   <details><summary>Answer hint</summary>

   Liveness of the process, not the agent (DESIGN section 13, question 4).

   </details>

3. Why revert instead of force-push?
   <details><summary>Answer hint</summary>

   History keeps the evidence.

   </details>

4. What is the cost of a rollback that needs a rebuild?
   <details><summary>Answer hint</summary>

   Lead time, and a longer outage.

   </details>

## Phase 7: Pipeline exercises (extra)

Delivers: a test job that gates the deploy, pinned actions, a production environment with a reviewer, and an announcement step. Done when: a failing test blocks the deploy (red run kept as evidence), `test_workflows.py` still passes, and the announcement arrives.

### Stage 7.1: Test job, needs, and pinned actions

**Goal:** the learner proves the `test` job gates the deploy (a deliberate failure), then pins the third-party actions to commit SHAs.

**Files the learner creates or edits:** `<repo root>/.github/workflows/deploy.yml` (the action lines only, after the test job is seen working), and a throwaway failing test in the learner's own copy of p15 on a branch.

**Reference:** the 27 Nov pass added the test job to the reference (DESIGN section 12 item 3). `code/.github/workflows/deploy.yml:42-64` (the `test` job), `:66-67` (`deploy` with `needs: test`), `:7-10` (the SHA pinning note at the top of the file). Action lines to pin: `:49` and `:73` (checkout), `:52` (setup-python), `:104` (login). The reference uses tags, not SHAs, on purpose (see the note).

**Concepts to look up:** `jobs:` with two keys, `needs: test`, `actions/setup-python@<sha>`, `pytest` in p15's `code/` folder (the folder comes from `CAPSTONE_ROOT`), the commit SHA of an action (from its release page; verify on the day).

**Concept questions before coding:**
1. What does `needs:` do when the test job fails?
2. Why pin to a commit SHA and not `@v4`?

<details><summary>Answer key (tutor only)</summary>

1. The dependent job is skipped. Deploy never starts.
2. A tag can move. A SHA is fixed (DESIGN section 8, open question 4).

</details>

**Pseudocode:**
1. Read the `test` job in the reference (`deploy.yml:42-64`). Name the four steps: checkout, Python 3.12, install p15's `requirements.txt` and `requirements-dev.txt`, `pytest -q` in `APP_CONTEXT`.
2. Push a deliberate failing test in your own p15 copy, on a branch. Watch the `test` job go red and `deploy` show as skipped. Keep that red run as evidence, then revert the test.
3. For each `uses:` line (`:48`, `:52`, `:72`, `:104`), look up the commit SHA of the same release on the action's GitHub page. Replace the tag with that SHA and keep the tag as a comment, for example `# v4`. Do not copy a SHA from a chat or a blog.
4. Run `python -m pytest -q` in `code/`. The file still has 22 cases after the 27 Nov pass.

**Learner writes:** the red-run evidence on a branch, and the pinned action lines in the learner's copy of `deploy.yml`.

**Review checklist (tutor):**
1. `deploy` lists `needs: test` (line 67).
2. The test job has no Azure login (it needs none; the test in `test_workflows.py` checks this).
3. Each pinned action has a comment with its version.
4. `test_workflows.py` still passes (`python -m pytest -q` prints 22 passed, or the learner's new count).

**Common mistakes:**
- A SHA copied from the wrong release. Check the action's repository.
- The test job logs in to Azure. It does not need to.
- Forgetting the p15 requirements (`fastapi`, `langgraph`) in the test job.

**Verify:** `python -m pytest -q` in the learner's `code/` folder passes. Push a deliberate failing test in the learner's p15 copy on a branch, and show that `deploy` does not start (keep the red run).
Teardown: the test job uses no Azure resource. End with the teardown rule for any live resources.

**Known reference issues:** the test job is in the reference now, and it has never run. Two things can break it: p15's tests may need Azure or a database (the job fails, and that is the proof that the gate works, but the fix is in p15 or the test), and the `requirements-dev.txt` install is not checked. The SHAs are not written in the reference; the learner pins them.

**Recall questions after the stage:**
1. What does `needs:` change in the run graph?
2. Why pin actions?
3. Why no Azure login in the test job?

<details><summary>Answer points (tutor only)</summary>

1. Ordering and gating.
2. A fixed commit cannot change under you.
3. Least privilege; the test needs no cloud access.

</details>

**Done when:** the failing-test run is red, `deploy` is skipped, and the offline tests still pass.

### Stage 7.2: production environment with a reviewer

**Goal:** the deploy job runs in a `production` environment that requires a reviewer, and the learner knows the federated credential must change first.

**Files the learner creates or edits:** none in the workflows (the reference already has the lines). The learner creates the environment and the second federated credential in GitHub and Entra, and copies the `environment:` lines into the repo-root copies if they are not there yet.

**Reference:** `code/.github/workflows/deploy.yml:70` (`environment: production` on `deploy`), `code/.github/workflows/destroy.yml:34` (the same on `destroy`), `code/README.md` setup 2b (the credential and the reviewer), DESIGN section 12 (item 2), `docs/adr/ADR-001-oidc-over-client-secret.md:23` (consequence: a second credential).

**Concepts to look up:** `environment:` on a job, required reviewers (repository settings), the subject `repo:OWNER/REPO:environment:production`, `az ad app federated-credential create` (verify flags).

**Concept questions before coding:**
1. What happens to the deploy the moment `environment: production` is added, before a new credential exists?
2. Why does a reviewer gate help?

<details><summary>Answer key (tutor only)</summary>

1. The OIDC subject changes to the environment form. The old credential does not match, so login fails with "no matching federated identity" (PHASES troubleshooting table).
2. A person must approve each deploy, which stops a bad push reaching live apps.

</details>

**Pseudocode:**
1. Add a federated credential with the subject `repo:OWNER/REPO:environment:production` first (code/README.md setup 2b). Do this before any push that reaches the `environment:` line.
2. Create the `production` environment in repository settings and add a required reviewer.
3. Check the `environment:` lines (`deploy.yml:70`, `destroy.yml:34`) are present in the repo-root copies.
4. Push a change to `main`. The run waits at `deploy`. Approve it.
5. The offline test `test_deploy_and_destroy_wait_for_the_production_environment` checks both lines. Run it.

**Learner writes:** the new credential, the environment, and the reviewer setting. No workflow line, unless the repo-root copy is missing one.

**Review checklist (tutor):**
1. The new credential exists before the `environment:` line is pushed.
2. The `main` credential is still present (the test and the push both use it at different times).
3. The reviewer is a real person other than the pusher, if the repository allows it.
4. The learner confirms the repo-root copy of `destroy.yml` has the `environment:` line (`destroy.yml:35`).

**Common mistakes:**
- Adding `environment:` first. The deploy fails on login.
- Creating the credential with the branch subject. It must be the environment subject.
- Expecting the destroy workflow to ask for approval. It does not use the environment (state this as an open question).

**Verify:** a push to `main` pauses at "Waiting for review", and after approval the deploy and the smoke test run green.
Teardown: a waiting job costs nothing; the approved deploy keeps live apps running. End with the teardown rule at the top.

**Known reference issues:** the reference now has `environment: production` on both `deploy` and `destroy` (27 Nov pass). Neither has run, so the reviewer, the second credential and the login after the change are untested. If the learner wants the destroy workflow to skip the reviewer, delete its `environment:` line (`destroy.yml:34`), and the destroy then uses the `main` subject again.

**Recall questions after the stage:**
1. What is the new subject for the deploy?
2. Why keep the `main` credential?
3. What does a reviewer gate not protect against?

<details><summary>Answer points (tutor only)</summary>

1. The environment subject.
2. The branch credential is still in use by some flows.
3. A human can approve a bad build; the smoke test and rollback still matter.

</details>

**Done when:** the paused deploy waits for approval and then runs green.

### Stage 7.3: Announce each deploy (exercise)

**Goal:** after a successful deploy, a step posts the URL and the short commit to a chat channel through an incoming webhook stored as a secret. Nothing is posted on a failed run.

**Files the learner creates or edits:** `<repo root>/.github/workflows/deploy.yml` (only if the learner wants a different message). The learner creates the webhook and the secret in GitHub. No file holds the webhook URL.

**Reference:** `code/.github/workflows/deploy.yml:180-195` (the announcement step, added in the 27 Nov pass; it skips when the secret is empty and warns when the post fails). `:169-178` (the summary step, the same values written to the run summary). `code/tests/test_workflows.py` (the last test function checks the secret name and the skip line). Webhook creation steps: `code/README.md`, "Announcement webhook".

**Concepts to look up:** `secrets.DEPLOY_WEBHOOK_URL` (learner-chosen name), `env:` for a secret, `if: success()` (the default), `curl -X POST -H "Content-Type: application/json" -d`, a JSON body built with `printf` or `jq -n`, the channel's webhook format (Slack and Teams differ; verify the current format on the day).

**Concept questions before coding:**
1. Why pass the webhook URL through `env:` and not in the `run:` script?
2. Why should the announcement step run only on success?

<details><summary>Answer key (tutor only)</summary>

1. A webhook URL is a credential: anyone with it can post. Through `env:`, it is masked in logs and never pasted into the script text.
2. A failed deploy is not a release. The diagnostics already show the failure, and a "deployed" message would mislead the channel.

</details>

**Pseudocode:**
1. Read the reference step (`deploy.yml:180-195`). Its `if:` is the default `success()`, so it skips after any failed step.
2. Map the webhook secret to an env variable in the step's `env:` (`deploy.yml:182`).
3. If the variable is empty, print a notice and exit 0 (`deploy.yml:184-186`), so a missing webhook does not fail the deploy.
4. Build a short message with the web URL and the short commit (`${GITHUB_SHA::7}`), and the JSON body with `jq -n --arg` (`deploy.yml:188-189`).
5. POST with `curl -sS` (`:191`). A failed POST prints a warning, not an error, because the release already succeeded (`:194`). Do not add `--fail` to make it a red run.

**Learner writes:** the webhook and the secret `DEPLOY_WEBHOOK_URL` in GitHub. Optionally, a different message text, or the Teams payload.

**Review checklist (tutor):**
1. The webhook value comes from `secrets`, and no `echo` or `set -x` prints it.
2. The step runs only on success (no `if: always()`).
3. An empty secret gives a notice, not a failure. A failed post gives a warning, not a failure.
4. The message has the URL and the commit, not the image digest or any secret.

**Common mistakes:**
- `set -x` at the top of the step. It prints the URL with the secret in it.
- `if: always()` on the step. It announces failed deploys.
- Using `>` to a file instead of posting. The step runs without sending anything.

**Verify:** a successful run posts one message to the channel. An empty secret prints the notice and the run stays green. `python -m pytest -q` still passes.
Teardown: no Azure change. Remove the webhook in the chat tool when the course ends.

**Known reference issues:** no webhook is created in the reference. The payload is Slack-style JSON (`{"text": ...}`). Teams Workflows expects an Adaptive Card, so the Teams learner changes the `jq` line (`deploy.yml:189`). The formats change over time (verify on the day). `curl` for a webhook is not an LLM call, so the LangChain-only rule does not apply. Never run the step with `set -x`.

**Recall questions after the stage:**
1. Why is a webhook URL a secret?
2. Why does the step not fail when the secret is missing?
3. Why only on success?

<details><summary>Answer points (tutor only)</summary>

1. It is a credential for posting.
2. The announcement is optional; the deploy is the product.
3. A failed deploy is not a release.

</details>

**Done when:** the message arrives on a successful run, and an empty secret gives the notice with a green run.

**Phase 7 end (tutor):**

- **Evidence Ledger prompt:** Ask the learner to report **Ran & Passed** (the red test run and the skipped deploy, the approved deploy, the posted message), **Read statically** (the pinned action lines), **Untested** (a SHA pin that the learner has not checked against its release page).

**Interview questions** (the four questions are visible; the hints are collapsed):

1. What does `needs:` change, and what does it not protect?
   <details><summary>Answer hint</summary>

   The deploy waits for the test and is skipped when it fails. It does not check that the tests cover the change.

   </details>

2. Why pin actions to SHAs?
   <details><summary>Answer hint</summary>

   A moved tag can change code (DESIGN section 8).

   </details>

3. What does an environment reviewer protect against?
   <details><summary>Answer hint</summary>

   A human approves each deploy; an approved bad build still gets through.

   </details>

4. Why does an environment change the OIDC subject?
   <details><summary>Answer hint</summary>

   The token carries the environment name, so the subject changes (ADR-001).

   </details>

## Phase 8: Ship and retro

Delivers: a retro with three measured deploy durations, the cost check, the open questions the learner chose, and four interview answers with a critique. Done when: the retro lists the three durations, the minutes and storage figures, and the answers.

### Stage 8.1: Measure three deploys and the cost

**Goal:** three pushes to `main` that change app code (or three runs of the deploy) are timed against the N1 target, and the cost figures from DESIGN section 11 are checked.

**Files the learner creates or edits:** the learner's retro notes.

**Reference:** DESIGN N1 (target, under 10 minutes), DESIGN section 10 (live evaluation), DESIGN section 11 (cost, to verify), PHASES phase 8.

**Concepts to look up:** the Actions run page (start, end, duration), the billed minutes on the workflow's usage page, `gh run list --workflow deploy.yml` (read-only; verify flags with `--help`), `az containerapp revision list` for the revision name, `az acr show-usage --name "$ACR_NAME"` (verify flags with `--help`).

**Concept questions before coding:**
1. What counts as the start and the end of a deploy?
2. Why measure three runs and not one?

<details><summary>Answer key (tutor only)</summary>

1. Start at the push (the run's start time), end when the smoke step prints its result.
2. One run includes cold-start noise. Three gives a range (DESIGN section 10).

</details>

**Pseudocode:**
1. Push three small app changes to `main`, spaced apart, or re-run the deploy three times.
2. For each run, note the start time, the end time, and the duration.
3. Note the revision name for each run.
4. Compare with the 10-minute target.
5. Note the Actions minutes billed for the three runs, and the registry usage from `az acr show-usage`. Compare with DESIGN section 11. Every figure there is an estimate with a formula: put your measured minutes and the current rate into the formula, and write the result as "measured" or "estimated" in the retro.
6. Fill in the cost formula for one month of this pipeline: `billable minutes = max(0, deploys x measured minutes per run + destroys x minutes per run - included minutes)`. Then the Azure rows, using the formula in DESIGN section 11.

**Learner writes:** the three rows in the retro notes: run link, duration, revision name, result. Then one row for minutes and one for registry usage.

**Review checklist (tutor):**
1. Three runs, not one.
2. Each row has a run link, a duration, a revision name and a result.
3. The learner states whether each run met the target.
4. The cost rows cite the pricing page used, with the date, and say which figure is measured and which is an estimate.

**Common mistakes:**
- Timing from the local push instead of the run start.
- Counting a red run as a deploy.
- Mixing runs from before and after a change.
- Copying the DESIGN section 11 figures without checking them on the day.

**Verify:** the three rows exist and each run link opens. Pass: all three results are recorded, whatever they are.
Teardown: the deploys left the apps live. End with the teardown rule at the top.

**Known reference issues:** none. The N1 target is a target, not a measured result. The cost figures in DESIGN section 11 are estimates with formulas (27 Nov pass), not measured on this project. The test job (stage 7.1) adds minutes to every run, so the measured figure includes it.

**Recall questions after the stage:**
1. What is lead time?
2. What does a failure rate tell you?
3. Why keep red runs?

<details><summary>Answer points (tutor only)</summary>

1. Commit to running in production.
2. Delivery quality.
3. Evidence of failure modes.

</details>

**Done when:** three measured rows and the cost rows are in the retro notes.

### Stage 8.2: Retro and the open questions

**Goal:** the learner writes the retro, chooses which open questions to do, and answers the four interview questions.

**Files the learner creates or edits:** the learner's retro notes.

**Reference:** DESIGN section 12 (open questions 1 to 7), DESIGN section 13 (interview questions), PHASES phase 8.

**Concepts to look up:** delivery metrics (lead time, deploy duration, change failure rate), the open questions as decisions.

**Concept questions before coding:**
1. Which open question matters most before a team uses this pipeline?
2. What would you measure next month?

<details><summary>Answer key (tutor only)</summary>

1. Usually the identity split (DESIGN open question 1), because one identity can deploy and destroy.
2. Lead time, deploy duration, failure rate, and the number of rollbacks.

</details>

**Pseudocode:**
1. Write the three durations from stage 8.1 and the cost rows.
2. Pick the open questions you will do, and say why each one matters.
3. Answer the four interview questions from DESIGN section 13 in your own words.
4. Write a short critique of each answer.
5. Run the teardown rule: destroy the throwaway group and confirm the main group is gone. Then confirm the Entra app is gone (stage 5.3), or record that you ticked `keep_entra_app` to keep it for a later deploy.

**Learner writes:** the retro notes.

**Review checklist (tutor):**
1. The durations match the run pages.
2. At least one open question is chosen, with a reason.
3. The four answers name a real failure mode, not a slogan.
4. The teardown is confirmed with `az group exists --name "$AZ_RESOURCE_GROUP"` printing `false`.

**Common mistakes:**
- A retro that lists features but no measurements.
- Answers that repeat the hints. Ask for the failure they prevent.
- Leaving the group up after the retro.

**Verify:** the retro lists the three durations and the answers. `az group exists --name "$AZ_RESOURCE_GROUP"` prints `false` after teardown.
Teardown: this stage ends the project. Confirm no billable resource is left, and check the next-day cost view.

**Known reference issues:** the reference open questions are unresolved (DESIGN section 12). The Evidence Ledger must list them as untested.

**Recall questions after the stage:**
1. What is change failure rate?
2. Which open question would you take first and why?
3. What proves the project is finished?

<details><summary>Answer points (tutor only)</summary>

1. The share of deploys needing a fix or rollback.
2. Answers vary; the reason must name a risk.
3. Resources gone, the identity decided, and the retro written.

</details>

**Done when:** the retro is written, the group is confirmed gone, and the learner has the Evidence Ledger.

**Phase 8 end (tutor):**

- **Evidence Ledger prompt:** Ask the learner to report **Ran & Passed** (the three run links and durations, the `pytest` count), **Read statically** (the cost pages used), **Untested** (every open question not chosen, and the cost figures until checked on the day).

**Interview questions** (the four questions are visible; the hints are collapsed):

1. What is lead time, and how did you measure it?
   <details><summary>Answer hint</summary>

   Commit to live; from the run times.

   </details>

2. What is change failure rate?
   <details><summary>Answer hint</summary>

   Share of deploys that need a fix or rollback.

   </details>

3. Which open question would you take first?
   <details><summary>Answer hint</summary>

   Usually the identity split (DESIGN open question 1).

   </details>

4. What is the one thing the pipeline still misses?
   <details><summary>Answer hint</summary>

   Agent behaviour after the deploy (DESIGN section 13, question 4).

   </details>

Critique every answer bluntly after the learner gives it. Name what is missing and what would fail first in production.

## Phase gates (tutor reminders)

- Do not push app code to `main` until phase 2 is complete. A push without secrets fails at the pre-flight check.
- Keep the destroy run for last, and run the right word only on a throwaway group.
- Destroy deletes the Entra identity unless `keep_entra_app` is ticked. Run it only after the last deploy (stage 5.3).
- End every session with the teardown rule at the top.
