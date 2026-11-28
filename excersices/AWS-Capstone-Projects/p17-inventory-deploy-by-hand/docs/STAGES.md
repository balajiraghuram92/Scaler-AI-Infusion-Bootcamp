# p17 Deploy it yourself: tutoring stages

How to use: one stage per tutoring turn group. Do the stages in order. Never skip "Learner writes" or "Review checklist". Keep the answer keys hidden until the learner has answered.

- Learner folder: `excersices/Capstone-Practice/p17-inventory-deploy-by-hand/`. Mirror the reference layout inside it: `code/deploy/`, `code/deploy/docker/`, `code/tests/`. All "Files" paths are relative to the learner folder.
- Reference: `excersices/AWS-Capstone-Projects/p17-inventory-deploy-by-hand/code/`. All "Reference" paths and line numbers are relative to that folder. The reference was never run, so it can be wrong. Check the "Known reference issues" line of each stage before the learner runs anything.
- The app is p15's. Its code is at `excersices/AWS-Capstone-Projects/p15-inventory-start-here/code/` (or the learner's own copy beside this project). Script 01 finds it, or `APP_CODE_DIR` overrides it.

**Cost rule (read before every stage).** Billing starts with the first billable resource: the Container Registry (Basic, a daily fee), the PostgreSQL Flexible Server (B1ms, the largest cost, billed hourly while it exists), Log Analytics (per GB ingested), and Key Vault (per operation, small). Container Apps are near free while scaled to zero, but stage 7.1 keeps one api replica running for the test. Stages 2.2, 3.3, 4.1, 4.2, 5.2, 6.1 to 6.3, 7.1, 7.2, 9.1 to 9.3 and 10.2 create or run billable resources. Stage 10.1 stops PostgreSQL, which saves compute but not storage. Price check on the day: DESIGN section 11 is an estimate.
- Every stage ends with `bash code/deploy/99-teardown.sh` when the learner stops working. Stages before 02 have no group yet, so they end with `az group exists --name "$RG_NAME"`, which must print `false`. Phases 9 to 11 need the platform up, so end them with teardown only when the learner is done with the whole project.
- Teardown deletes the group, so the next session starts again at stage 2.1. Key Vault keeps its name for 90 days after the group is deleted. Before re-running 03, either purge the vault (`az keyvault purge --name "$KV_NAME"`) or change `KV_NAME` in `01-env.sh`.
- Never run 03 twice in one group. Its header says it is not idempotent.

## Module warm-up (once, before Phase 1)

1. Why does every script `source` one names file and call `require_set` before it touches Azure?
2. Why does the API's revision hold `keyvaultref:` and not the secret value?
3. What do `set -euo pipefail` and `-o tsv` each change in a script that calls `az`?
4. Why is one resource group the unit of cost and cleanup?

<details><summary>Answer key (tutor only)</summary>

1. One place for names (no drift between scripts). Placeholders and blanks stop the run before any billable call (`01-env.sh:45-58`).
2. The value stays in Key Vault. The revision stores a reference, and the managed identity reads the value at start. Rotation needs no redeploy (ADR-002, `docs/adr/ADR-002-key-vault-references-not-env-values.md`).
3. `-e` stops on the first failing command, `-u` stops on an unset variable, `pipefail` makes a pipe fail if any part fails. `-o tsv` gives a plain value with no quotes or JSON, so it can go into a variable.
4. Deleting the group removes every resource inside it, so nothing is left billing (DESIGN D8).

</details>

## Phase 0: Prerequisites (not scripted)

Delivers: an Azure subscription you can bill-check, Docker running, `psql` installed, and a budget alert. Done when: `az account show --query name -o tsv` prints your subscription, `docker info` works, `command -v psql` prints a path, and the budget is listed in Cost Management.

### Stage 0.1: Subscription and budget

**Goal:** the right subscription is selected and a budget alert exists before anything billable is created.

**Files the learner creates or edits:** none in the repo. Notes go in the learner's own notebook (subscription name, budget amount, alert percentages). No keys or passwords.

**Reference:** `code/README.md` "What you need first" (the list), `docs/PHASES.md` (phase 0 row), `docs/DESIGN.md` section 11 (cost estimate), `docs/DESIGN.md` section 0 rows S5, S7 and S8 (the site's accounts and budget).

**Concepts to look up:** `az login`, `az account list`, `az account set --subscription`, `az account show --query name -o tsv`, Cost Management budgets (portal, or `az consumption budget create`; check the flags with `--help`, not verified in this review).

**Concept questions before coding:**
1. What does `az account set` change, and what does `az login` do?
2. Does a budget stop spending? (It alerts. It does not cap.)

<details><summary>Answer key (tutor only)</summary>

1. `az login` signs you in. `az account set` picks the subscription that later commands use. Both are needed; the wrong one bills the wrong account.
2. No. A budget sends alerts. Spend keeps going until resources are deleted. That is why teardown matters.

</details>

**Pseudocode:**
1. Run `az login` in your terminal.
2. List subscriptions with `az account list`, and read the names.
3. Select one with `az account set --subscription <name or id>`.
4. Confirm with `az account show --query name -o tsv`.
5. Create a monthly budget with a low amount and alerts at 80 and 100 percent.

**Learner writes:**
- Notes: the subscription name, the budget amount, the alert percentages.
- Nothing else. There is no code in this stage.

**Review checklist (tutor):**
1. The subscription named in the notes is the one `az account show` prints.
2. The budget exists in Cost Management with at least one alert.
3. The notes contain no key, password or token.
4. `AZ_SUBSCRIPTION_ID` (set in stage 1.1) will be this subscription's ID.

**Common mistakes:**
- Creating the budget after the first resource. Check the order of the notes.
- Selecting a shared work subscription. Compare the name with what the learner expects.
- Pasting `AZURE_API_KEY` into the notes. Tell the learner to delete it.

**Verify:** `az account show --query name -o tsv` prints the intended subscription. The budget is listed under Cost Management > Budgets. Pass: both show the same subscription.
Teardown: nothing is billable yet. Run `az group list --query "[].name" -o tsv` and confirm no group for this project is listed.

**Known reference issues:** none in code. The reference has no budget script. Cost figures are estimates (DESIGN section 11).

**Recall questions after the stage:**
1. What does `az account set` change for later commands?
2. Why is a budget an alert and not a cap?
3. Which Azure unit holds all billable resources here?

<details><summary>Answer points (tutor only)</summary>

1. The default subscription for every later `az` command.
2. It only notifies. Only deleting resources stops charges.
3. The resource group, deleted by `99-teardown.sh`.

</details>

**Done when:** the subscription check and the budget check both pass, and the learner has confirmed no project group exists.

### Stage 0.2: Tools check

**Goal:** Azure CLI, Docker, `openssl` and `psql` answer, and the learner knows the machine's CPU architecture.

**Files the learner creates or edits:** none.

**Reference:** `code/README.md` "What you need first" (the list), `code/deploy/05-build-and-push.sh:4` (why `linux/amd64`), `code/deploy/07-restart-test.sh:13-16` (the `psql` check).

**Concepts to look up:** `docker info`, `docker info --format '{{.OSType}} {{.Architecture}}'`, `uname -m`, `openssl rand -hex 32`, `az version`, `command -v psql`, `brew install libpq`.

**Concept questions before coding:**
1. Why does script 05 pass `--platform linux/amd64`?
2. Why do scripts use `openssl rand -hex` and not base64 for the database password?

<details><summary>Answer key (tutor only)</summary>

1. Container Apps runs amd64 images. An Apple Silicon machine builds arm64 by default, which fails with `exec format error` in the cloud.
2. Hex uses only letters and digits, so the password needs no URL escaping in `database-url` (`code/deploy/03-postgres.sh:74`).

</details>

**Pseudocode:**
1. Check the Azure CLI answers (`az version`).
2. Check Docker is running (`docker info`).
3. Check `psql` is on the path (`command -v psql`). If not, install it (on macOS, `brew install libpq`, then `brew link --force libpq`).
4. Read the architecture (`uname -m`, and the Docker architecture).
5. Check `openssl` makes a value (`openssl rand -hex 4`). Do not save the output.

**Learner writes:** nothing. Notes: the architecture, the versions, and the `psql` path.

**Review checklist (tutor):**
1. The learner says `arm64` or `x86_64` from `uname -m`, and knows script 05 forces amd64 anyway.
2. `docker info` returns server details, not an error.
3. `command -v psql` prints a path. Script 07 stops without it.
4. `openssl` output is not saved anywhere.

**Common mistakes:**
- Docker Desktop installed but not started. `docker info` shows a connection error.
- WSL without Docker Desktop integration. `docker` is missing inside WSL.
- Treating the `openssl` test value as a secret to keep. It is a throwaway.
- `psql` installed by Homebrew but not linked. `command -v psql` prints nothing. Run `brew link --force libpq`.

**Verify:** `docker info --format '{{.OSType}} {{.Architecture}}'` prints `linux` and an architecture. `az version` prints the CLI version. `command -v psql` prints a path. Pass: all three answer.
Teardown: nothing billable. Run `az group list --query "[].name" -o tsv` and confirm nothing from this project is listed.

**Known reference issues:** none. The reference README has a "Verify on first install" list (`code/README.md`). Treat the Azure CLI flags in these scripts as unverified until the first run.

**Recall questions after the stage:**
1. Why must the image platform be amd64 on an Apple Silicon machine?
2. What does Docker's `info` check prove?
3. Why is a random value from `openssl` not written to a file?

<details><summary>Answer points (tutor only)</summary>

1. Must say: Container Apps runs amd64, so an arm64 image fails to start.
2. Must say: the Docker daemon is running and reachable from this shell.
3. Must say: secrets stay out of files; they go to Key Vault in stage 3.2.

</details>

**Done when:** `docker info`, `az version` and `command -v psql` all answer, and the learner has named the architecture.

### Phase 0 end: Evidence Ledger and senior questions

**Evidence Ledger prompt.** Ask the learner to report *Ran & Passed* (the `az account show`, `docker info` and `command -v psql` output), *Read statically* (the notes, with no secrets), and *Untested* (the budget alert, which is checked in the portal and not by a command here).

Four senior interview questions:
1. Why set a budget before the first billable resource?
2. How would you show a team that a test subscription is clean?
3. Which role would you give the person who runs these scripts, and why not Owner?
4. What would you share with a teammate, and what would you never share?

<details><summary>Answer hints (tutor only)</summary>

1. An alert does not cap spend; the first resource can bill before anyone notices.
2. The group's absence and the next-day cost view (DESIGN section 11).
3. Contributor on the group, Key Vault officer only during setup (DESIGN N5).
4. The names file without values; never keys, passwords or vault contents.

</details>

Critique every answer bluntly after the learner gives it. Name what is missing and what would fail first in production.

## Phase 1: Names (01-env.sh)

Delivers: one names file with every value set, a p15 path that resolves, and a fail-fast check. Done when: the file sources cleanly, no `REPLACE-ME` value is left, `APP_CODE_DIR` ends in `p15-inventory-start-here/code`, and `require_set` prints `ok`.

### Stage 1.1: Fill the names file

**Goal:** `code/deploy/01-env.sh` exports the 16 names the scripts need, with values the learner chose.

**Files the learner creates or edits:** `code/deploy/01-env.sh`.

**Reference:** `code/deploy/01-env.sh:7-22` (the exports). Line 15 is `PG_VERSION`, line 16 is `MY_PUBLIC_IP`, line 22 is `IMAGE_TAG`.

**Concepts to look up:** `export`, shell variable versus environment variable, quoting with `"..."`, Key Vault name rules (3 to 24 letters, digits and hyphens), registry name rules (5 to 50 letters and digits, no hyphens), `AZ_LOCATION` (a region with PostgreSQL and Container Apps quota).

**Concept questions before coding:**
1. Why are names in one file, and not typed into each script?
2. Why must `PG_ADMIN` not be `admin` or `postgres` (`01-env.sh:13`)?

<details><summary>Answer key (tutor only)</summary>

1. Every script reads the same values, so a rename happens once. Re-running the steps with other names needs one edit (DESIGN N4).
2. Those are the common default logins. Azure refuses them for PostgreSQL, and a guessable admin name helps an attacker.

</details>

**Pseudocode:**
1. Start from the reference file's header and the `set -euo pipefail` line (`01-env.sh:5`). Keep the same header comment.
2. Write one `export NAME="value"` line for each of the 16 names. Use the same names as the reference.
3. Keep `PG_DB` and `PG_VERSION` as in the reference, or change `PG_VERSION` after checking the region's offer.
4. Replace each placeholder with a value you chose. Check each name against its length and character rules.
5. Put your public IPv4 address in `MY_PUBLIC_IP`. Do not put any password or key here.

**Learner writes:**
- The shebang line and the header comment.
- `set -euo pipefail`.
- Sixteen `export` lines, in the reference's order.
- Nothing secret.

**Review checklist (tutor):**
1. All 16 names are exported and spelled as in `01-env.sh:7-22`.
2. `ACR_NAME` has only letters and digits. `KV_NAME` is 3 to 24 characters.
3. `PG_ADMIN` is not `admin` or `postgres`.
4. `MY_PUBLIC_IP` is a single IPv4 address.
5. No value looks like a key, password or token.

**Common mistakes:**
- Hyphens in `ACR_NAME`. Spot it by the name's characters, then point at `01-env.sh:10`.
- A name already taken somewhere in Azure. It fails later in 02 or 03. Ask the learner to check with `az acr check-name --name <name>` (verify flags with `--help`).
- `IMAGE_TAG` left as the placeholder. `require_set` will catch it in stage 1.2.

**Verify:** from `excersices/Capstone-Practice/p17-inventory-deploy-by-hand/`, run `bash -c 'source code/deploy/01-env.sh && echo "$ACR_NAME $KV_NAME $RG_NAME"'`. It prints the three names with no `REPLACE-ME`.
Teardown: nothing created. Run `bash -c 'source code/deploy/01-env.sh && az group exists --name "$RG_NAME"'` and confirm it prints `false`.

**Known reference issues:** none in the values. The `APP_CODE_DIR` path is in the next stage.

**Recall questions after the stage:**
1. Why does `ACR_NAME` reject hyphens?
2. Why do the names live in a file and not in your shell history?
3. What does `PG_VERSION` control and why check it on the day?

<details><summary>Answer points (tutor only)</summary>

1. Must say: registry names allow only letters and digits.
2. Must say: the file is repeatable, and no secret is in it.
3. Must say: the PostgreSQL versions Azure offers differ by region.

</details>

**Done when:** the verify command prints three names and none is a placeholder.

### Stage 1.2: require_set and the p15 path

**Goal:** `require_set` exits with status 1 and names the first bad variable, and `APP_CODE_DIR` points at a real p15 `code/` folder, either beside this project or set by the learner.

**Files the learner creates or edits:** `code/deploy/01-env.sh` (the lower part: lines 24 to 58 of the reference's shape).

**Reference:** `code/deploy/01-env.sh:25-26` (`DEPLOY_DIR`, `DOCKER_DIR`), `code/deploy/01-env.sh:28-43` (the `APP_CODE_DIR` search and override), `code/deploy/01-env.sh:45-58` (`require_set`).

**Concepts to look up:** `BASH_SOURCE[0]`, `dirname`, `$( cd ... && pwd )`, indirect expansion `${!name}`, `[[ -z "$v" || "$v" == REPLACE-ME* ]]` (glob match), `exit 1` in a sourced file, `>&2`, `${APP_CODE_DIR:-}` (default when unset), `[[ -d "$path" ]]`.

**Concept questions before coding:**
1. Why does `require_set` loop and report every bad name, not just the first?
2. What does `exit 1` do if you `source` the file in your interactive shell?
3. Why does the `APP_CODE_DIR` search try two paths?

<details><summary>Answer key (tutor only)</summary>

1. A single run then shows the full list, so the learner fixes all of them at once.
2. It closes the shell itself. That is why the checks run with `bash -c '...'`.
3. The learner's `Capstone-Practice` copy is one level up from the deploy folder's parent, and the reference copy sits in `AWS-Capstone-Projects`. Either layout must work.

</details>

**Pseudocode:**
1. Compute `DEPLOY_DIR` from `BASH_SOURCE[0]`, so the scripts work from any folder.
2. Compute `DOCKER_DIR` from `DEPLOY_DIR`.
3. If `APP_CODE_DIR` is empty, loop over two candidate paths built from `DEPLOY_DIR` with `../`. Take the first that is a directory.
4. Resolve the chosen path to an absolute path with `cd` and `pwd`. Export `APP_CODE_DIR`, even when it is empty.
5. Write `require_set()` with a loop over all 16 names. For each name, read the value with `${!name}`.
6. If the value is empty or starts with `REPLACE-ME`, print a message naming the variable (never its value) to stderr, and set a flag.
7. After the loop, `exit 1` if the flag is set.

**Learner writes:**
- The two path lines.
- The `APP_CODE_DIR` block: the `if`, the `for` over two candidates, the `break`, and the export.
- `require_set()` with the name loop and the flag.

**Review checklist (tutor):**
1. The loop lists all 16 names, the same set as the exports (compare `01-env.sh:47-48` with `01-env.sh:7-22`).
2. The placeholder test catches both empty and `REPLACE-ME*`.
3. The error message names the variable and never prints its value.
4. `APP_CODE_DIR` resolves: `ls "$APP_CODE_DIR/app"` shows `api.py`, `db`, `agent`, `core`, `ui.py`.
5. `set -euo pipefail` is still the first executable line.

**Common mistakes:**
- The loop list drifts from the exports. A missing name passes silently. Compare the two lists.
- `[ "$v" == REPLACE-ME ]` matches only the exact text. The reference uses a glob in `[[ ]]`.
- The second candidate path has one `../` more than the first. Count the levels from `DEPLOY_DIR` (`code/deploy`) out to `excersices/`.
- A `$( )` that fails inside `export` does not stop the script. The reference avoids this by exporting after the `if`.

**Verify:**
- `bash -c 'source code/deploy/01-env.sh && require_set && echo ok'` prints `ok` when everything is filled.
- With one placeholder left, the same command prints `ERROR: <NAME> is still a placeholder` and `echo $?` gives `1`.
- `bash -c 'source code/deploy/01-env.sh && echo "$APP_CODE_DIR" && ls "$APP_CODE_DIR/app"'` prints a path ending in `p15-inventory-start-here/code`, then lists the p15 app.
- To test the override, `APP_CODE_DIR=/some/other/code bash -c 'source code/deploy/01-env.sh && echo "$APP_CODE_DIR"'` prints the value you set.
Teardown: nothing created. Use `az group exists` as in stage 1.1.

**Known reference issues:**
- Fixed in the 27 Nov fix pass: the old path (`../../../p15-inventory-start-here/code` only) worked from the reference folder but not from `Capstone-Practice`, and failed silently inside `$( )`. The new lines search both layouts and print nothing on failure. Script 05 then stops with a clear message.

**Recall questions after the stage:**
1. Why use `${!name}` in the loop?
2. Why does the check run in `bash -c` and not in your shell?
3. Why does `export VAR="$(cmd)"` not stop `set -e` when `cmd` fails?

<details><summary>Answer points (tutor only)</summary>

1. Must say: indirect expansion reads the variable named by `name`.
2. Must say: the `exit` would close the shell that sourced the file.
3. Must say: the exit status comes from `export`, which succeeds, so `set -e` does not catch the failed command.

</details>

**Done when:** both verify commands behave as described, `APP_CODE_DIR` shows the p15 folder, and `ls "$APP_CODE_DIR/app"` shows the app.

### Phase 1 end: Evidence Ledger and senior questions

**Evidence Ledger prompt.** Ask the learner to report *Ran & Passed* (the `require_set` ok run, the placeholder failure with its exit code, and the `APP_CODE_DIR` path), *Read statically* (the names list against the exports), and *Untested* (the `APP_CODE_DIR` override on a different machine layout).

Four senior interview questions:
1. Why put names in one file?
2. Why fail before touching Azure?
3. Where should a secret be typed, and why not in this file?
4. How would you check name availability for a team with many engineers?

<details><summary>Answer hints (tutor only)</summary>

1. One source, repeatable (DESIGN N4).
2. A half-created environment still bills.
3. Key Vault, ADR-002.
4. Check before create; a naming convention with an owner prefix.

</details>

Critique every answer bluntly after the learner gives it. Name what is missing and what would fail first in production.

## Phase 2: Resource group and registry (02-resource-group-and-registry.sh)

Delivers: the resource providers, the resource group, and a Basic registry with the admin user off. Done when: `az acr show --name "$ACR_NAME" --query provisioningState -o tsv` prints `Succeeded`.

### Stage 2.1: Providers and resource group

**Goal:** the five resource providers are registered and `$RG_NAME` exists in `$AZ_LOCATION`.

**Files the learner creates or edits:** `code/deploy/02-resource-group-and-registry.sh` (lines 1 to 15 of the reference's shape).

**Reference:** `code/deploy/02-resource-group-and-registry.sh:4-15`. Lines 8 (subscription), 10-13 (providers), 15 (group).

**Concepts to look up:** `source "$(dirname "$0")/01-env.sh"`, `az account set --subscription`, `az provider register --namespace --wait --output none`, `az group create --name --location`.

**Concept questions before coding:**
1. Why register the providers before creating resources?
2. Why does the provider loop use `--wait`?

<details><summary>Answer key (tutor only)</summary>

1. A new subscription may not have the provider for App, Registry, PostgreSQL, Key Vault or Log Analytics. Creation fails until it is registered.
2. Registration takes time. `--wait` blocks until it completes, so the next command does not race it.

</details>

**Pseudocode:**
1. Write the shebang, a usage comment, and `set -euo pipefail`.
2. Source `01-env.sh` with a path relative to the script (`dirname "$0"`), then call `require_set`.
3. Set the subscription from `$AZ_SUBSCRIPTION_ID`.
4. Loop over the five provider namespaces (App, ContainerRegistry, DBforPostgreSQL, KeyVault, OperationalInsights). Register each with `--wait --output none`.
5. Create the resource group in `$AZ_LOCATION`.

**Learner writes:**
- Shebang, usage comment, `set -euo pipefail`.
- The source line and `require_set`.
- The subscription line.
- A `for provider in ...; do ... done` loop over the five names.
- The `az group create` line.

**Review checklist (tutor):**
1. The five provider names are exact. `Microsoft.DBforPostgreSQL` has the capital letters from `02:11`.
2. The subscription comes from `$AZ_SUBSCRIPTION_ID`, not a pasted GUID.
3. Every `az` call has `--output none`, except where a value is printed.
4. The group uses `$RG_NAME` and `$AZ_LOCATION`.

**Common mistakes:**
- `Microsoft.Postgres` as the provider name. The error says the namespace is unknown. Point at `02:11`.
- Running the script in a shell that has not sourced the names.
- Skipping `require_set`. Then a placeholder reaches Azure.

**Verify:** from `excersices/Capstone-Practice/p17-inventory-deploy-by-hand/`, run `bash code/deploy/02-resource-group-and-registry.sh` (this creates the group). Then `az group exists --name "$RG_NAME"` prints `true`.
Teardown: the group is free by itself. End the stage with `bash code/deploy/99-teardown.sh`, then `az group exists --name "$RG_NAME"` prints `false`.

**Known reference issues:** none for this stage. DESIGN section 9 says 02 is safe to re-run. That is not verified.

**Recall questions after the stage:**
1. Why register providers at all?
2. What is the resource group's job here?
3. What does `source` do to the names?

<details><summary>Answer points (tutor only)</summary>

1. Must say: a new subscription lacks them, so creation of the services fails until they are registered.
2. Must say: one delete removes everything inside it, which is the boundary for cost and cleanup.
3. Must say: it runs the file in the current shell, so the `export` lines take effect.

</details>

**Done when:** `az group exists --name "$RG_NAME"` printed `true` before teardown, and the learner ended the stage with teardown.

### Stage 2.2: Registry with admin off

**Goal:** a Basic Container Registry exists with the admin user disabled, and its login server is printed.

**Files the learner creates or edits:** `code/deploy/02-resource-group-and-registry.sh` (the registry lines).

**Reference:** `code/deploy/02-resource-group-and-registry.sh:16-20`.

**Concepts to look up:** `az acr create --sku Basic --admin-enabled false`, `az acr show --query loginServer -o tsv`, `az acr show --query adminUserEnabled -o tsv`. Admin user versus managed identity (DESIGN D4).

**Concept questions before coding:**
1. Why is the admin user disabled?
2. What does the Basic SKU give up compared with Premium?

<details><summary>Answer key (tutor only)</summary>

1. Admin credentials would be a second long-lived secret to protect. Pulls use the managed identity's `AcrPull` role instead (DESIGN D4).
2. Premium adds private endpoints and geo-replication. Basic is enough for a demo, and it costs less.

</details>

**Pseudocode:**
1. Create the registry in `$RG_NAME` and `$AZ_LOCATION` with the name `$ACR_NAME`.
2. Pass `--sku Basic` and `--admin-enabled false`.
3. Print the login server with `az acr show --query loginServer -o tsv`.

**Learner writes:**
- The `az acr create` command with its flags (`--name`, `--resource-group`, `--location`, `--sku`, `--admin-enabled`).
- The echo line with the login server.

**Review checklist (tutor):**
1. `--admin-enabled false` is present and exact.
2. No command in the script reads admin credentials (`az acr credential show` must not appear).
3. The name comes from `$ACR_NAME`.
4. The output lines do not print any credential.

**Common mistakes:**
- `--admin-enabled true` copied from a tutorial. Point at `02:17`.
- A registry name with hyphens. The create fails before billing starts. Point at `01-env.sh:10`.
- A different resource group in the create than in `$RG_NAME`.

**Verify:** `az acr show --name "$ACR_NAME" --query provisioningState -o tsv` prints `Succeeded`. `az acr show --name "$ACR_NAME" --query adminUserEnabled -o tsv` prints `false`.
Teardown: the registry bills daily. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:** none in code. The admin-user setting is intentional (D4).

**Recall questions after the stage:**
1. Why is `adminUserEnabled` false?
2. What is the registry login server used for?
3. What does Basic give up?

<details><summary>Answer points (tutor only)</summary>

1. Must say: no second long-lived secret; pulls use the identity.
2. Must say: it is the host part of every image reference, used in 05 and 06.
3. Must say: Premium features such as private endpoints and geo-replication.

</details>

**Done when:** both checks print the expected values, and the learner ended with teardown.

### Phase 2 end: Evidence Ledger and senior questions

**Evidence Ledger prompt.** Ask the learner to report *Ran & Passed* (the verify commands run, with output), *Read statically* (lines reviewed, not run), and *Untested* (anything still unrun, for example the region's quota).

Four senior interview questions:
1. Why is the resource group the cost boundary?
2. Why disable the registry admin user?
3. When would you choose Premium for the registry?
4. What is the risk of a single shared subscription for a team?

<details><summary>Answer hints (tutor only)</summary>

1. One delete removes every child resource.
2. No second long-lived secret (D4).
3. Private endpoints and geo-replication.
4. Blast radius and mixed billing.

</details>

Critique every answer bluntly after the learner gives it. Name what is missing and what would fail first in production.

## Phase 3: Key Vault and PostgreSQL (03-postgres.sh)

Delivers: a Key Vault with RBAC, six secrets written without putting any value on the command line, a PostgreSQL server and database, and the `database-url` secret for the login `inventory_app`. Done when: the vault lists six names and the server state is `Ready`.

### Stage 3.1: Key Vault and the officer role

**Goal:** a Key Vault with RBAC on, and the learner's user holds `Key Vault Secrets Officer` on it. The required variables are checked.

**Files the learner creates or edits:** `code/deploy/03-postgres.sh` (lines 1 to 20 of the reference's shape).

**Reference:** `code/deploy/03-postgres.sh:6-12` (strict mode, source, placeholder and variable checks), `code/deploy/03-postgres.sh:14-20` (vault and role).

**Concepts to look up:** `: "${AZURE_API_KEY:?message}"`, `az keyvault create --enable-rbac-authorization true`, `az keyvault show --query id -o tsv`, `az ad signed-in-user show --query id -o tsv`, `az role assignment create --assignee-object-id --assignee-principal-type User --scope`.

**Concept questions before coding:**
1. What does `: "${AZURE_API_KEY:?message}"` do when the variable is unset?
2. Why grant the officer role to yourself, and when should it be removed (DESIGN N5)?

<details><summary>Answer key (tutor only)</summary>

1. It prints the message to stderr and exits. The message names the variable and does not print the value.
2. The learner needs it to write secrets in this stage. Removing it afterwards keeps least privilege (DESIGN section 8).

</details>

**Pseudocode:**
1. Write the header comment, `set -euo pipefail`, the source line, and `require_set`.
2. Add one `:?` check for each of `AZURE_API_KEY`, `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`. Give each a message that tells the learner which shell command to run.
3. Create the vault with RBAC enabled, in `$RG_NAME` and `$AZ_LOCATION`.
4. Read the vault ID and your user's object ID.
5. Create the role assignment for `Key Vault Secrets Officer` at the vault scope.

**Learner writes:**
- Header, strict mode, source, `require_set`.
- Three `:?` checks.
- The vault create with `--enable-rbac-authorization true`.
- `KV_ID` and `ME_OBJECT_ID` variables.
- The role assignment.

**Review checklist (tutor):**
1. The three `:?` messages name the variable and do not expand it (no `$AZURE_API_KEY` inside the message).
2. The vault has `--enable-rbac-authorization true`.
3. The role name is `Key Vault Secrets Officer`, exact.
4. The scope is the vault ID (`$KV_ID`), not the resource group.
5. `--assignee-principal-type User` is present.

**Common mistakes:**
- The role at resource-group scope. It works, but it is wider than needed. Point at `03:19-20`.
- Missing `--assignee-principal-type User`. The lookup of the object fails.
- `az ad signed-in-user show` fails when logged in as a service principal. Note it for later.

**Verify:** `az keyvault show --name "$KV_NAME" --query properties.enableRbacAuthorization -o tsv` prints `true`. `az role assignment list --scope "$(az keyvault show --name "$KV_NAME" --query id -o tsv)" --query "[].roleDefinitionName" -o tsv` lists `Key Vault Secrets Officer`.
Teardown: vault costs are per operation and small. End with `bash code/deploy/99-teardown.sh`. If this stage fails halfway, teardown and start again. Do not re-run 03 in the same group.

**Known reference issues:** the script is not idempotent (its header, `03-postgres.sh:5`). It has no check for an existing vault.

**Recall questions after the stage:**
1. What does `:?` do?
2. Why RBAC and not access policies?
3. Why is the officer role temporary?

<details><summary>Answer points (tutor only)</summary>

1. Must say: it fails with a message when the variable is unset or empty, before any billable call.
2. Must say: one authorization model for vault, registry and other resources, with roles scoped to the resource.
3. Must say: writing secrets needs it; the apps only read them, so it is wider than they need.

</details>

**Done when:** both verify commands print the expected values.

### Stage 3.2: kv_set and the three generated secrets

**Goal:** `azure-api-key`, `inventory-api-key` and `pg-admin-password` exist in the vault, and so do the two least-privilege passwords (`inventory-app-db-password`, `inventory-retention-db-password`, added 28 Nov). No value is printed, and no value is on the command line.

**Files the learner creates or edits:** `code/deploy/03-postgres.sh` (the retry helper and three calls).

**Reference:** `code/deploy/03-postgres.sh:22-43` (`kv_set`: the temporary file on lines 26-29, the retry loop on 30-37, the cleanup and error on 38-42), `code/deploy/03-postgres.sh:45-49` (the five calls; 48-49 are the two least-privilege passwords, added 28 Nov).

**Concepts to look up:** function syntax, `local`, `mktemp`, `chmod 600`, `printf '%s'`, `rm -f`, `az keyvault secret set --vault-name --name --file --output none`, `openssl rand -hex 32`, `openssl rand -hex 24`, `return $status`.

**Concept questions before coding:**
1. Why does `kv_set` retry? (Role assignments take a minute or two.)
2. Why does the value go through a file and not through `--value`?
3. Why hex for the password?

<details><summary>Answer key (tutor only)</summary>

1. The officer role from stage 3.1 is not yet effective. Writes fail for a short time (DESIGN section 9).
2. `--value` puts the secret in the process list, where other users on the machine can read it for the seconds the command runs. `--file` keeps it out of that list (ADR-002).
3. Hex has no characters that need escaping in a URL (`03-postgres.sh:47`).

</details>

**Pseudocode:**
1. Define `kv_set` with two parameters, the secret name and the value. Store them, and a `status` set to 1, in `local` variables.
2. Make a temporary file with `mktemp`. Set its mode to 600 and write the value into it with `printf '%s'`.
3. Loop six attempts. Call `az keyvault secret set` with `--file` pointing at the temporary file. On success, set `status` to 0 and break.
4. On failure, print an attempt message to stderr and `sleep 20`.
5. After the loop, remove the temporary file. If `status` is still 1, print an error that names the secret and not the value. Return `status`.
6. Call `kv_set` for `azure-api-key` with `$AZURE_API_KEY`, and for `inventory-api-key`, `pg-admin-password`, `inventory-app-db-password` and `inventory-retention-db-password` with `openssl rand`.

**Learner writes:**
- The `kv_set` function (temporary file, six attempts, 20 seconds apart, cleanup, return status).
- Three `kv_set` calls with the exact secret names.

**Review checklist (tutor):**
1. The value is written to the file, and the file is passed with `--file`. There is no `--value` in the script.
2. Six attempts and a 20-second sleep (`03:30-36`).
3. The secret names match exactly: `azure-api-key`, `inventory-api-key`, `pg-admin-password`, `inventory-app-db-password`, `inventory-retention-db-password`.
4. No `echo` or `printf` prints a value to the screen. The `printf` writes only to the temporary file.
5. The temporary file is removed on every path after the loop, and `status` decides the return value.
6. There is no `2>/dev/null` on the `az` call. The Key Vault message must be visible.

**Common mistakes:**
- A secret name typo. Stage 6.2 then fails with a Key Vault reference error. Compare with `06:33-35`.
- Printing `$value` in an error message.
- Going back to `--value` because it looks simpler. It puts the secret on the command line (point at `03:31`).
- Adding `2>/dev/null` to quiet the retries. It hides the real reason for a failed write (point at `03:31`).

**Verify:** `az keyvault secret list --vault-name "$KV_NAME" --query "[].name" -o tsv` lists the five names above, without `database-url` (that comes in stage 3.3). Do not run `secret show` where logs are shared. A failed attempt shows the Key Vault message on screen before the retry line.
Teardown: end with `bash code/deploy/99-teardown.sh`.

**Known reference issues:**
- Fixed in the 27 Nov fix pass: the old `kv_set` used `--value` and `2>/dev/null`. The current version uses `--file` and shows errors.
- The residual that remains is in stage 3.3 (the `--admin-password` flag on the server create).

**Recall questions after the stage:**
1. Why retry the write?
2. What is the cost of hiding stderr?
3. Where do the generated values go?

<details><summary>Answer points (tutor only)</summary>

1. Must say: the role takes a minute or two to apply, so early writes are refused.
2. Must say: the learner cannot tell a permission error from a bad name.
3. Must say: only into Key Vault, never printed and never on the command line.

</details>

**Done when:** the vault lists three names, no value appeared in the output, and `grep -n -- "--value" code/deploy/03-postgres.sh` prints nothing.

### Stage 3.3: PostgreSQL server, firewall and database-url

**Goal:** a PostgreSQL Flexible Server exists in state `Ready`, with a firewall rule for your IP and one for Azure services, a database named `$PG_DB`, and the `database-url` secret. This stage starts the largest charge in the project.

**Files the learner creates or edits:** `code/deploy/03-postgres.sh` (lines 49 to 75 of the reference's shape).

**Reference:** `code/deploy/03-postgres.sh:52` (read the password), `:53-59` (the residual comment and the server create), `:61-64` (firewall), `:66-75` (database, FQDN, the app password, `database-url` for `inventory_app`, unset), `:77-79` (output).

**Concepts to look up:** `az postgres flexible-server create --tier Burstable --sku-name Standard_B1ms --storage-size 32 --public-access --admin-user --admin-password --version --yes`, `az postgres flexible-server firewall-rule create --start-ip-address --end-ip-address`, `az postgres flexible-server db create`, `az postgres flexible-server show --query fullyQualifiedDomainName -o tsv`, the URL form `postgresql+psycopg://user:password@host:5432/db?sslmode=require`, `unset`.

**Concept questions before coding:**
1. What does the firewall rule from `0.0.0.0` to `0.0.0.0` allow?
2. Why does the URL go straight to Key Vault and not to a variable you print?
3. Which flag in this stage still puts the password on the command line, and why is it not fixed?

<details><summary>Answer key (tutor only)</summary>

1. It admits every Azure service. Any tenant's service can reach the port and try the password. This is the known weakness (DESIGN section 8, section 12 item 2).
2. The URL contains the password. Writing it to Key Vault through `kv_set` keeps it out of output, out of logs and out of the command line.
3. `--admin-password` on `az postgres flexible-server create` (line 55). The Azure CLI has no file or stdin option for it. It is the residual in ADR-002 and DESIGN section 12 item 7.

</details>

**Pseudocode:**
1. Read `pg-admin-password` from Key Vault into `PG_PASSWORD` with `--query value -o tsv` (for the server create only).
2. Create the server with `$PG_SERVER`, `$PG_ADMIN`, `$PG_VERSION`, Burstable B1ms, 32 GB, and `--public-access "$MY_PUBLIC_IP"`, with `--yes`. Add the comment that names the residual.
3. Create the firewall rule `allow-azure-services` with the range `0.0.0.0` to `0.0.0.0`.
4. Create the database `$PG_DB`.
5. Read the server's FQDN. Read `inventory-app-db-password` into `APP_PASSWORD`. Build the URL for the login `inventory_app` with `sslmode=require` and call `kv_set database-url`.
6. `unset PG_PASSWORD`. Echo the server name. List the secret names.

**Learner writes:**
- The `PG_PASSWORD` read.
- The server create with all its flags, and the residual comment above it.
- The Azure-services firewall rule.
- The database create.
- `PG_FQDN`, the `database-url` call, `unset`.
- The output lines (server name and secret list).

**Review checklist (tutor):**
1. `--public-access` uses `$MY_PUBLIC_IP`, and the learner knows what happens when the IP changes.
2. The URL includes `?sslmode=require`.
3. `database-url` is written through `kv_set`, never echoed.
4. `unset PG_PASSWORD` is present.
5. The line matches the test in `tests/test_scripts.py:42-50`: no literal `password=` assignment. The only `--admin-password` is the one on the server create (`tests/test_scripts.py:53-62`).
6. The comment for the firewall rule says "DESIGN section 12, open question 2", not "DESIGN D10" (the old comment that pointed at a decision that does not exist).

**Common mistakes:**
- The region has no B1ms offer. Point the learner to `az postgres flexible-server list-skus --location <region>` (phase 0 concepts in `docs/PHASES.md`).
- The URL without `sslmode=require`. The app's TLS requirement fails.
- The IP changed since 03. Stage 7.2 fails with the firewall message.
- Writing `--admin-password` anywhere else, for example in `07`. The test at `tests/test_scripts.py:53-62` fails.

**Verify:** `az postgres flexible-server show --resource-group "$RG_NAME" --name "$PG_SERVER" --query state -o tsv` prints `Ready`. `az keyvault secret list --vault-name "$KV_NAME" --query "[].name" -o tsv` lists six names.
Teardown: this stage bills while the server exists. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:**
- Fixed: the comment on the firewall rule cited "DESIGN D10", which does not exist. It now cites DESIGN section 12 item 2.
- Fixed: `database-url` used to be passed to `az keyvault secret set --value`, which put the password on the command line. It now goes through `kv_set` and a file.
- Residual (not fixed, by design of the Azure CLI): `--admin-password` on the server create. See ADR-002.
- Fixed 28 Nov: the app connects as `inventory_app`, not the admin (`03-postgres.sh:74`, DESIGN section 12 item 5). The role itself is made by script 09 (stage 9.1).

**Recall questions after the stage:**
1. What does `sslmode=require` protect?
2. Why does the app use the admin login here?
3. Why is the Azure-services rule a risk?

<details><summary>Answer points (tutor only)</summary>

1. Must say: the connection is encrypted in transit between the app and the server.
2. Must say: simplicity. It is the reference's shortcut, flagged as open question 5. A least-privilege role is the next step.
3. Must say: any Azure tenant's service can reach the server, which widens the surface beyond your own network.

</details>

**Done when:** the server is `Ready`, the vault lists six names, the learner can name the residual flag, and the learner ended with teardown.

### Phase 3 end: Evidence Ledger and senior questions

**Evidence Ledger prompt.** Ask the learner to report *Ran & Passed* (verify commands run, with output), *Read statically* (for example the `kv_set` change and the `tests/test_scripts.py` checks, read but not run), and *Untested* (the role re-run in 6.1, the Azure-services firewall, the residual flag).

Four senior interview questions:
1. Why RBAC on the vault, and not access policies?
2. What is the risk of the Azure-services firewall rule, and what is the next step?
3. Why is the app's admin login a problem, and what does the fix look like?
4. Script 03 is not idempotent. How would you make it safe to re-run?

<details><summary>Answer hints (tutor only)</summary>

1. One authorization model across resources.
2. Any tenant's service can reach the port; next step is a private endpoint (DESIGN section 12 item 2, phase 12).
3. Least privilege (DESIGN section 12 item 5). Done 28 Nov: the api's login is `inventory_app`, with the grants in stage 9.1.
4. Check for existing names before create, and skip the create when the resource exists.

</details>

Critique every answer bluntly after the learner gives it. Name what is missing and what would fail first in production.

## Phase 4: Container Apps environment (04-container-apps-env.sh)

Delivers: a Log Analytics workspace (30-day retention) and a Container Apps environment connected to it. Done when: the environment's `provisioningState` is `Succeeded`.

### Stage 4.1: Log Analytics workspace

**Goal:** a workspace with 30-day retention exists, and its customer ID and shared key are in shell variables only.

**Files the learner creates or edits:** `code/deploy/04-container-apps-env.sh` (lines 1 to 15 of the reference's shape).

**Reference:** `code/deploy/04-container-apps-env.sh:8` (extension), `code/deploy/04-container-apps-env.sh:10-15` (workspace and keys).

**Concepts to look up:** `az extension add --name containerapp --upgrade --yes`, `az monitor log-analytics workspace create --retention-time 30`, `workspace show --query customerId -o tsv`, `workspace get-shared-keys --query primarySharedKey -o tsv`.

**Concept questions before coding:**
1. Why 30 days of retention?
2. Why does the shared key stay in a shell variable and not in a file?

<details><summary>Answer key (tutor only)</summary>

1. Enough time to debug a failed deploy, with less ingestion cost than a long period (DESIGN section 3, Log Analytics row).
2. A file would be a secret at rest. A variable lives only in the shell session.

</details>

**Pseudocode:**
1. Write the header, strict mode, source and `require_set`.
2. Add the containerapp extension with `--upgrade --yes`.
3. Create the workspace with `$LA_NAME` and 30 days of retention.
4. Read the customer ID into `LA_CUSTOMER_ID`.
5. Read the primary shared key into `LA_SHARED_KEY`.

**Learner writes:**
- Header, strict mode, source, `require_set`.
- The extension line.
- The workspace create.
- The two reads.

**Review checklist (tutor):**
1. Retention is 30 (`--retention-time 30`).
2. The shared key is the primary one.
3. The shared key is not echoed or saved.
4. The commands use `--resource-group "$RG_NAME"` and `--workspace-name "$LA_NAME"`.

**Common mistakes:**
- Using `secondarySharedKey`. It works, but the header says primary.
- Forgetting `--resource-group`. The command errors about a missing argument.
- Printing `LA_SHARED_KEY` to check it.

**Verify:** `az monitor log-analytics workspace show --resource-group "$RG_NAME" --workspace-name "$LA_NAME" --query retentionInDays -o tsv` prints `30`.
Teardown: Log Analytics bills per GB ingested, which is small here. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:** none.

**Recall questions after the stage:**
1. What does retention control?
2. Why is the key in a variable?
3. What is the workspace for?

<details><summary>Answer points (tutor only)</summary>

1. Must say: how long the logs are kept, and so what they cost to store.
2. Must say: no secret at rest.
3. Must say: container logs for the apps in this environment (`az containerapp logs show` reads them).

</details>

**Done when:** retention reads `30` and the learner ended with teardown.

### Stage 4.2: Container Apps environment

**Goal:** the environment `$ACA_ENV` exists, is connected to the workspace, and the shared key is unset.

**Files the learner creates or edits:** `code/deploy/04-container-apps-env.sh` (lines 17 to 21 of the reference's shape).

**Reference:** `code/deploy/04-container-apps-env.sh:17-21`.

**Concepts to look up:** `az containerapp env create --logs-workspace-id --logs-workspace-key`, `unset`, the Consumption environment (no workload profile flags).

**Concept questions before coding:**
1. What is an environment, and what does an app run inside it?
2. What does `unset LA_SHARED_KEY` protect?

<details><summary>Answer key (tutor only)</summary>

1. The shared host for the apps: networking, logs and scale. Apps are created inside it in stage 6.2, and the api's internal address is only reachable from inside it.
2. It removes the key from the shell's memory after its last use.

</details>

**Pseudocode:**
1. Create the environment with `$ACA_ENV`, `$RG_NAME` and `$AZ_LOCATION`.
2. Pass the workspace customer ID for `--logs-workspace-id`, and the shared key for `--logs-workspace-key`.
3. `unset LA_SHARED_KEY`.
4. Echo which environment and workspace were created.

**Learner writes:**
- The `az containerapp env create` line with both logs flags.
- `unset LA_SHARED_KEY`.
- The echo line.

**Review checklist (tutor):**
1. `--logs-workspace-id` gets the customer ID (`LA_CUSTOMER_ID`), not the resource ID.
2. `unset` runs after the create.
3. No workload profile flags are mixed in (this is the Consumption environment).
4. The echo line prints names only.

**Common mistakes:**
- The resource ID in place of the customer ID. Point at `04:12-13`.
- Environment creation takes several minutes. The learner thinks it hangs.
- An old containerapp extension. Stage 4.1 `--upgrade` fixes it.

**Verify:** `az containerapp env show --name "$ACA_ENV" --resource-group "$RG_NAME" --query properties.provisioningState -o tsv` prints `Succeeded`.
Teardown: the environment is cheap when idle. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:** none.

**Recall questions after the stage:**
1. What does Consumption mean for cost?
2. Why is the customer ID needed, not the resource ID?
3. What does `unset` do?

<details><summary>Answer points (tutor only)</summary>

1. Must say: pay per use, with scale to zero, so idle cost is near zero.
2. Must say: the flag's contract expects the customer ID.
3. Must say: it removes the variable from the shell, so the key is no longer in memory.

</details>

**Done when:** `provisioningState` is `Succeeded` and the learner ended with teardown.

### Phase 4 end: Evidence Ledger and senior questions

**Evidence Ledger prompt.** Ask the learner to report *Ran & Passed* (the verify commands run), *Read statically* (the workspace and environment lines reviewed), and *Untested* (the environment's log flow, which is seen first in phase 6).

Four senior interview questions:
1. What does the environment give the apps?
2. Consumption or dedicated: what changes?
3. How long should logs be kept?
4. How would you rotate the workspace key?

<details><summary>Answer hints (tutor only)</summary>

1. Shared networking, logs and scale, and the private address of the api.
2. Cost model and scale to zero.
3. Debugging window against ingestion cost.
4. Regenerate the key, then update the environment. The shared key is used only at create time here.

</details>

Critique every answer bluntly after the learner gives it. Name what is missing and what would fail first in production.

## Phase 5: Build and push (05-build-and-push.sh)

Delivers: two Dockerfiles, and both images in the registry. Done when: `az acr repository list --name "$ACR_NAME" -o tsv` lists both names, and the api image is `linux/amd64`.

### Stage 5.1: The two Dockerfiles

**Goal:** `code/deploy/docker/Dockerfile.api` and `code/deploy/docker/Dockerfile.web` exist, each with the right requirements file, command and port.

**Files the learner creates or edits:** `code/deploy/docker/Dockerfile.api`, `code/deploy/docker/Dockerfile.web`.

**Reference:** `code/deploy/docker/Dockerfile.api:1-20` (`FROM` line 2, `requirements.txt` lines 10-11, `COPY app/` line 13, user lines 15-17, `EXPOSE` line 19, `CMD` line 20). `code/deploy/docker/Dockerfile.web:1-20` (`requirements-ui.txt` lines 11-12, comment line 10, `COPY app/` line 14, user lines 16-17, `EXPOSE` line 19, `CMD` line 20). The build context's ignore file is p15's `code/.dockerignore`.

**Concepts to look up:** `FROM python:3.12-slim`, `ENV`, `WORKDIR`, `COPY`, `RUN pip install -r`, `useradd --system --uid 10001`, `USER`, `EXPOSE`, exec-form `CMD`, `uvicorn app.api:create_app --factory`, `python -m app.ui`, Docker layer caching.

**Concept questions before coding:**
1. Why copy `requirements` before the app code?
2. Why does the web image not need the database libraries?

<details><summary>Answer key (tutor only)</summary>

1. Docker caches layers. The dependency layer stays cached while only app code changes.
2. The UI calls the API over HTTP and never imports database code (p15 `requirements-ui.txt`: Gradio and httpx only).

</details>

**Pseudocode:**
1. For each file: `FROM python:3.12-slim`, the three `ENV` settings, `WORKDIR /srv`.
2. Copy the matching requirements file first, then `pip install -r`.
3. Copy `app/` into the image.
4. Create a non-root user with uid 10001, then switch to it.
5. `EXPOSE` the port and set the `CMD`. The api runs uvicorn on 8000. The web runs `python -m app.ui` on 7860.

**Learner writes:**
- `Dockerfile.api` with the api requirements, `CMD` and port 8000.
- `Dockerfile.web` with `requirements-ui.txt`, `CMD` and port 7860.

**Review checklist (tutor):**
1. The api uses `requirements.txt`. The web uses `requirements-ui.txt`.
2. Both create a non-root user and switch to it before `CMD`.
3. The ports match `06-deploy-apps.sh` targets (8000 at `06:54` for the api, 7860 at `06:76` for the web).
4. Neither file copies `.env`.
5. The `CMD` for the api uses `--factory`.

**Common mistakes:**
- Copying `.env` into the image. The p15 `.dockerignore` blocks it only if the build context is p15's `code/`.
- The wrong port. The apps then show no ingress response.
- Shell-form `CMD`. Signals are not passed to the process.

**Verify:** `grep -n "^CMD\|^EXPOSE" code/deploy/docker/Dockerfile.api code/deploy/docker/Dockerfile.web` shows the two lines for each file.
Teardown: nothing billable yet. Confirm with `az group exists --name "$RG_NAME"`, which prints `true` if stage 4.2 is still up. End with `bash code/deploy/99-teardown.sh` at the end of the session.

**Known reference issues:** the reference `Dockerfile.web` comment (line 10) was corrected in review. The reference README has a "Verify on first install" list (`code/README.md`).

**Recall questions after the stage:**
1. Why a non-root user?
2. Why exec-form `CMD`?
3. What does `EXPOSE` do?

<details><summary>Answer points (tutor only)</summary>

1. Must say: least privilege inside the container, so a compromised process can change less.
2. Must say: the process receives stop and restart signals directly.
3. Must say: it documents the port; it does not publish it. Ingress is set in 06.

</details>

**Done when:** both `CMD` and `EXPOSE` lines match the reference for each file.

### Stage 5.2: Build and push

**Goal:** `inventory-api:$IMAGE_TAG` and `inventory-web:$IMAGE_TAG` are in the registry, and the api image is `linux/amd64`. The build stops with a message if `APP_CODE_DIR` is wrong.

**Files the learner creates or edits:** `code/deploy/05-build-and-push.sh`.

**Reference:** `code/deploy/05-build-and-push.sh:9-12` (the `APP_CODE_DIR` check), `:14-15` (login), `:17-18` (image names), `:21-22` (builds), `:23-24` (push), `:26-27` (echo).

**Concepts to look up:** `az acr show --query loginServer -o tsv`, `az acr login --name`, `docker build --platform linux/amd64 -f <Dockerfile> -t <tag> <context>`, `docker push`, `docker image inspect --format '{{.Os}}/{{.Architecture}}'`, `[[ ! -d "${APP_CODE_DIR:-}/app" ]]`.

**Concept questions before coding:**
1. What does `-f` select, and what does the last argument select?
2. Why is the build context the p15 folder and not this one (DESIGN F3)?
3. What does the `APP_CODE_DIR` check protect you from?

<details><summary>Answer key (tutor only)</summary>

1. `-f` picks the Dockerfile. The last argument is the context: the files the build can `COPY`.
2. The app lives in p15. Copying it here would make two copies that drift apart.
3. A build from the wrong folder fails late, at `COPY app/`, after the registry login. The check stops it first, with a message that says what to set.

</details>

**Pseudocode:**
1. Source `01-env.sh` and call `require_set`.
2. Check that `$APP_CODE_DIR/app` is a directory. If not, print a message that names the variable and exit 1.
3. Read the login server into `LOGIN_SERVER`. Run `az acr login --name "$ACR_NAME"`.
4. Build the two image names as `$LOGIN_SERVER/inventory-api:$IMAGE_TAG` and `.../inventory-web:...`.
5. Build the api image with `--platform linux/amd64`, the api Dockerfile from `$DOCKER_DIR`, and `$APP_CODE_DIR` as context. Do the same for web.
6. Push both. Echo both names.

**Learner writes:**
- Header, strict mode, source, `require_set`.
- The `APP_CODE_DIR` check.
- The login server and `az acr login`.
- Two image name variables.
- Two `docker build` lines.
- Two `docker push` lines and two echo lines.

**Review checklist (tutor):**
1. Both builds have `--platform linux/amd64`.
2. The context is `$APP_CODE_DIR`, the last argument. The check at `05:9-12` must come before the build.
3. Each Dockerfile is the one for its image.
4. The tags use `$IMAGE_TAG`, not `latest`.
5. No `docker login` with a password appears.

**Common mistakes:**
- Context is the p17 folder. The build then has no `app/` and fails at `COPY`.
- Missing `--platform` on Apple Silicon. The cloud shows `exec format error`.
- Docker not running. `docker build` fails at once.
- Setting `APP_CODE_DIR` to the p15 `code/` folder's parent. The check fails with the message.

**Verify:** `az acr repository list --name "$ACR_NAME" -o tsv` lists `inventory-api` and `inventory-web`. `docker image inspect "$(az acr show --name "$ACR_NAME" --query loginServer -o tsv)/inventory-api:$IMAGE_TAG" --format '{{.Os}}/{{.Architecture}}'` prints `linux/amd64`.
Teardown: the build runs on your machine. The registry holds the images and bills daily. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:**
- The reference was never built. The first build may find an `APP_CODE_DIR` problem. The check at `05:9-12` names it.
- The p15 `.dockerignore` must be in the build context.

**Recall questions after the stage:**
1. Why does the image need a platform flag?
2. What does `docker push` need?
3. Why a tag from `IMAGE_TAG`?

<details><summary>Answer points (tutor only)</summary>

1. Must say: the cloud runs amd64, so an arm64 image fails to start.
2. Must say: an authenticated session with the registry, which `az acr login` gives.
3. Must say: each revision points at a named image, so you can roll back to a known version.

</details>

**Done when:** both repository names are listed and the api image reports `linux/amd64`.

### Phase 5 end: Evidence Ledger and senior questions

**Evidence Ledger prompt.** Ask the learner to report *Ran & Passed* (the `az acr repository list` and `docker image inspect` output), *Read statically* (the Dockerfiles and the `APP_CODE_DIR` check), and *Untested* (the image run locally, which nobody has done).

Four senior interview questions:
1. Why build from p15's folder and not copy the app?
2. Why does the cloud need amd64 images?
3. Why a non-root user in the image?
4. How would you make builds reproducible?

<details><summary>Answer hints (tutor only)</summary>

1. One source of truth (DESIGN F3).
2. The Container Apps host architecture.
3. Limits what a compromised process can do inside the container.
4. A pinned base image digest and pinned dependency versions (the requirements files use `>=` ranges, so builds are not yet reproducible).

</details>

Critique every answer bluntly after the learner gives it. Name what is missing and what would fail first in production.

## Phase 6: Deploy the apps (06-deploy-apps.sh)

Delivers: one managed identity with two roles, the api app on internal ingress, and the web app on public ingress. Done when: the api's `ingress.external` is `false`, and the web URL returns HTTP 200 with the chat box.

### Stage 6.1: Managed identity and roles

**Goal:** one user-assigned identity holds `AcrPull` on the registry and `Key Vault Secrets User` on the vault.

**Files the learner creates or edits:** `code/deploy/06-deploy-apps.sh` (lines 1 to 27 of the reference's shape).

**Reference:** `code/deploy/06-deploy-apps.sh:10-11` (checks), `:13-16` (lookups), `:18-27` (identity, roles, wait).

**Concepts to look up:** `az identity create`, `az identity show --query id -o tsv`, `--query principalId`, `az role assignment create --assignee-object-id --assignee-principal-type ServicePrincipal --role AcrPull --scope`, `sleep`.

**Concept questions before coding:**
1. Why one identity for both apps?
2. Why wait 60 seconds after the role assignments?

<details><summary>Answer key (tutor only)</summary>

1. One identity with two roles is the least privilege the apps need (DESIGN N5). Two identities would double the things to audit.
2. Role assignments take time to apply (ADR-002, Consequences). Starting an app too early fails with a pull or Key Vault error.

</details>

**Pseudocode:**
1. Header, strict mode, source, `require_set`.
2. Check the two LLM variables with `:?` (`06:10-11`).
3. Read the registry ID, the vault ID and the vault URI (`properties.vaultUri`, which ends with a slash).
4. Create the identity with `$IDENTITY_NAME`. Read its ID and its principal ID.
5. Assign `AcrPull` at the registry scope. Assign `Key Vault Secrets User` at the vault scope. Both use `--assignee-principal-type ServicePrincipal`.
6. Print a message and `sleep 60`.

**Learner writes:**
- The checks, lookups, identity create and two reads.
- The two role assignments.
- The wait with its message.

**Review checklist (tutor):**
1. Exactly two roles. No `Contributor` and no `Owner`.
2. Each role is scoped to its resource (ACR ID, vault ID).
3. The principal type is `ServicePrincipal`.
4. `KV_URI` comes from `properties.vaultUri`.
5. The script creates no secrets here.

**Common mistakes:**
- `Key Vault Administrator` in place of `Key Vault Secrets User`. It is wider than needed.
- Role at resource-group scope. Works, but wider.
- No wait, so the revision fails with a Key Vault reference error (stage 6.2).

**Verify:** `az role assignment list --assignee "$(az identity show --resource-group "$RG_NAME" --name "$IDENTITY_NAME" --query principalId -o tsv)" --all -o table` lists `AcrPull` and `Key Vault Secrets User`.
Teardown: the identity is free. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:**
- Re-running 06 re-creates the role assignments. Azure may refuse a duplicate, and `set -e` then stops the script. DESIGN section 9 says 06 is safe to re-run, and the reference README says this is not verified. Test it on a throwaway group before you rely on it.

**Recall questions after the stage:**
1. Why a managed identity and not a key in the app?
2. What does `AcrPull` allow?
3. Why is `Key Vault Secrets User` enough for the apps?

<details><summary>Answer points (tutor only)</summary>

1. Must say: Azure supplies and rotates the credential, so there is no long-lived secret to store.
2. Must say: read-only access to images, so pulls only.
3. Must say: the apps read secrets and never write them.

</details>

**Done when:** the role list shows both roles and the learner ended with teardown.

### Stage 6.2: The api container app, private

**Goal:** `$API_APP` runs the api image on **internal** ingress, port 8000, scaling between 0 and 1 replica, with secrets read by reference. The api has no public address, and the laptop cannot reach it.

**Files the learner creates or edits:** `code/deploy/06-deploy-apps.sh` (lines 29 to 71 of the reference's shape, plus the revision suffix at line 47).

**Reference:** `code/deploy/06-deploy-apps.sh:32-36` (secrets), `:37-43` (env), `:47` (revision suffix), `:49-62` (update branch: the pre-fix check at `:51-58`, then the update with the model settings at `:59-62`), `:63-69` (create, with `--ingress internal` at `:67`), `:70-71` (FQDN).

**Concepts to look up:** `keyvaultref:<vault URI>secrets/<name>,identityref:<identity ID>`, `az containerapp create --secrets --env-vars --ingress internal --target-port --min-replicas --max-replicas --registry-server --registry-identity --user-assigned`, `az containerapp update --set-env-vars --revision-suffix`, `secretref:`, bash arrays and `"${ARRAY[@]}"`, `az containerapp show` as an existence test, `properties.configuration.ingress.external`, `az containerapp ingress enable --type internal --target-port`.

**Concept questions before coding:**
1. Why does the revision hold a reference and not the value?
2. What does scale to zero cost in latency?
3. What does `--ingress internal` change for the api's address, and what does the web app lose?

<details><summary>Answer key (tutor only)</summary>

1. The value stays in Key Vault. Rotation means a new version and a restart, not a redeploy (ADR-002).
2. The first request after idle waits 20 to 40 seconds for a cold start (DESIGN D6).
3. The api gets an address that only resolves inside the environment (`*.internal.<domain>`). Nothing on the internet can reach it, and the web app, inside the same environment, still can. The web app loses nothing it needs. A laptop cannot call the api directly, which is the point (ADR-004).

</details>

**Pseudocode:**
1. Build a secrets array with three `name=keyvaultref:...,identityref:...` entries: `database-url`, `azure-api-key`, `inventory-api-key`.
2. Build an env array: `DATABASE_URL`, `AZURE_API_KEY` and `INVENTORY_API_KEY` as `secretref:` entries; `AZURE_HAIKU_ENDPOINT` and `AZURE_HAIKU_MODEL_NAME` as plain values.
3. If the app exists (`az containerapp show` succeeds), update its image and set the two plain settings with `--set-env-vars`. Otherwise create it with `--ingress internal`, port 8000, replicas 0 to 1, the registry, the identity and both arrays.
4. Read its FQDN.
5. Check the private address: `ingress.external` must read `false`.

**Learner writes:**
- The secrets array (three entries).
- The env array (five entries).
- The create-or-update branch, with `--ingress internal` in the create and `--set-env-vars` in the update.
- The FQDN read.

**Review checklist (tutor):**
1. `identityref` is the user-assigned identity's ID, not its principal ID.
2. The three secret names match stage 3.2 exactly.
3. The env variable names match what p15 reads (`DATABASE_URL`, `AZURE_API_KEY`, `INVENTORY_API_KEY`, `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME`; see p15 `app/core/config.py:36` and `app/core/llminfo.py:27`).
4. `--ingress internal --target-port 8000`, `--min-replicas 0`, `--max-replicas 1` (line 67). There is no `--ingress external` for the api.
5. The update branch sets the two plain settings, so a model change takes effect (line 61), and it passes `--revision-suffix` (line 60), so the same image tag still rolls out.
5a. The update branch stops on external ingress (lines 53 to 58). The learner should read the message and not work around it by hand-editing the script.
6. No secret value is written in the file.

**Common mistakes:**
- A secret name typo. The revision fails with a Key Vault reference error.
- `secretref:` names one that is not in `--secrets`.
- Port 8080 in `--target-port`. The api listens on 8000.
- An api left from an earlier version keeps `--ingress external`. Script 06 stops with a message (line 53 to 58). The fix step is below in Verify.
- Using `curl` on the api FQDN from the laptop and expecting an answer. It fails to resolve. That is the design working.

**Verify:**
- `az containerapp show --name "$API_APP" --resource-group "$RG_NAME" --query properties.configuration.ingress.external -o tsv` prints `false`.
- `az containerapp show --name "$API_APP" --resource-group "$RG_NAME" --query properties.configuration.ingress.targetPort -o tsv` prints `8000`.
- `curl -s -m 10 "https://$(az containerapp show --name "$API_APP" --resource-group "$RG_NAME" --query properties.configuration.ingress.fqdn -o tsv)/health"` fails with a DNS error or a timeout. That is the expected result. The check from inside the web container is in stage 9.2.
- **Fix step, only if the first check printed `true`** (an api created before the ingress fix). Check the flags first with `az containerapp ingress enable --help` (not verified on the day). Then run `az containerapp ingress enable --name "$API_APP" --resource-group "$RG_NAME" --type internal --target-port 8000`, re-run the first check, and expect `false`. If the command refuses the change, delete the api (`az containerapp delete --name "$API_APP" --resource-group "$RG_NAME" --yes`), then re-run `bash code/deploy/06-deploy-apps.sh`.
- **Same-tag check:** after a re-run of 06 with the same `IMAGE_TAG`, `az containerapp revision list --name "$API_APP" --resource-group "$RG_NAME" --query "[].name" -o tsv` shows a new revision name. No new name means the suffix was not applied.
Teardown: the api bills only while awake. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:**
- Fixed in the 27 Nov fix pass: the api used to have external ingress, so the internet could call `/chat`. The reference now uses internal ingress (ADR-004).
- Fixed in the 27 Nov open-items pass: the update branch used to keep external ingress silently. It now stops at lines 53 to 58 and prints the fix command. The fix step is in Verify above, and it is not yet checked with a real `az` run.
- The first request after a cold start waits for the container to start. The tables must already exist from the seed (stage 9.1): p15's API does not create them (p15 `app/api.py`, 27 Nov change).

**Recall questions after the stage:**
1. What does `identityref` identify?
2. Why secrets and plain env values side by side?
3. What does `--max-replicas 1` limit?

<details><summary>Answer points (tutor only)</summary>

1. Must say: the managed identity that Key Vault checks before it returns the secret.
2. Must say: only what is secret needs the reference; non-secret settings are plain.
3. Must say: scale and cost ceiling, since the app is not built for many replicas.

</details>

**Done when:** `ingress.external` prints `false`, `targetPort` prints `8000`, the laptop curl fails as expected, and the learner ended with teardown.

### Stage 6.3: The web app and the chat check

**Goal:** `$WEB_APP` runs the web image on port 7860 with public ingress, calls the api over HTTPS inside the environment with the same key, and the chat box answers.

**Files the learner creates or edits:** `code/deploy/06-deploy-apps.sh` (lines 73 to 96 of the reference's shape).

**Reference:** `code/deploy/06-deploy-apps.sh:74-76` (secrets), `:77-80` (env), `:82-91` (create or update, with the revision suffix at `:84`), `:92-93` (FQDN), `:95-96` (echo). p15 `app/ui.py:19-31` (sends `X-API-Key`), `:41` (reads the URL and key), `:50` (port).

**Concepts to look up:** `INVENTORY_API_URL=https://<fqdn>`, `secretref:`, the `X-API-Key` header, `PORT` default 7860.

**Concept questions before coding:**
1. Why must the web and the api hold the same key?
2. Why does the web app get only one secret?

<details><summary>Answer key (tutor only)</summary>

1. The api rejects a missing or wrong `X-API-Key` with 401 (p15 `app/api.py:39-42`). Both must read the same secret.
2. Least privilege. The UI never touches the database or the LLM key.

</details>

**Pseudocode:**
1. Build a secrets array with one entry: `inventory-api-key`, a keyvaultref.
2. Build an env array: `INVENTORY_API_URL` as `https://` plus the api FQDN, and `INVENTORY_API_KEY` as a `secretref:`.
3. Create or update the web app on port 7860, using the web image.
4. Read the web FQDN and echo the URL.

**Learner writes:**
- The web secrets array (one entry).
- The web env array (two entries).
- The create-or-update branch for the web app.
- The FQDN read and the echo line.

**Review checklist (tutor):**
1. The web app references only `inventory-api-key`. No database or LLM secret.
2. `INVENTORY_API_URL` starts with `https://` and uses the api FQDN.
3. `--target-port 7860`, with `--ingress external`.
4. The api's secret name is the same as in 6.2.
5. The echo lines print URLs only.

**Common mistakes:**
- A different secret name for the web app. The chat returns 401.
- The URL without `https://`. The UI cannot reach the api.
- The api FQDN read before the api exists. Run 06 in order.

**Verify:** `curl -s -o /dev/null -w "%{http_code}\n" "https://<web FQDN>"` prints `200`. Open the web URL in a browser and ask a question. The first answer can take a minute while the api starts. A reply that says the stock item is not found is expected until phase 9 loads the seed.
Teardown: the apps bill only while awake. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:**
- No seed is loaded into the Azure database. Phase 9, stage 9.1 loads it by hand.

**Recall questions after the stage:**
1. Why does a wrong key give a 401 and not a 500?
2. Why does the web app not need `DATABASE_URL`?
3. Why is the URL built from the FQDN and not a fixed name?

<details><summary>Answer points (tutor only)</summary>

1. Must say: the api checks the header before the agent runs (`app/api.py:39-42`).
2. Must say: it calls the api over HTTP and never reads the database.
3. Must say: Azure assigns the name at creation, so the script reads it back.

</details>

**Done when:** the web URL returns 200, the chat box answers, and the learner ended with teardown.

### Phase 6 end: Evidence Ledger and senior questions

**Evidence Ledger prompt.** Ask the learner to report *Ran & Passed* (the ingress, target port and web URL checks, with output), *Read statically* (the 06 branches, including the update branch), and *Untested* (the re-run of 06 for the role assignments, and the update branch on an existing app).

Four senior interview questions:
1. What does scale to zero cost?
2. Why reference secrets instead of storing values?
3. Why is the api private, and what does the web app need to reach it?
4. What is a revision, and what happens on an update?

<details><summary>Answer hints (tutor only)</summary>

1. The cold start on the first request (D6).
2. Rotation without redeploy (ADR-002).
3. The internet cannot call the api, so a leaked API key on the internet is no longer an attack path (ADR-004). The web app reaches it inside the environment.
4. A new image or a changed template makes a new revision. Rolling back means activating an older revision. This is the basis for p18.

</details>

Critique every answer bluntly after the learner gives it. Name what is missing and what would fail first in production.

## Phase 7: Restart test (07-restart-test.sh)

Delivers: a script that starts the api, writes a marker row with `psql`, restarts the api revision, and reads the row back. Done when: it prints `PASS: restart-... survived the restart.` and the api's minimum replicas are back to 0.

### Stage 7.1: Helpers, psql and the wake-up wait

**Goal:** the script checks `psql`, reads the server FQDN and the password, creates a token, checks the api has external ingress `false`, keeps one api replica for the test with an exit trap that restores it, defines `run_sql`, `active_revision`, `replica_names` and `wait_for_api`, and waits until the api's active revision is both Healthy and Running.

**Files the learner creates or edits:** `code/deploy/07-restart-test.sh` (lines 1 to 80 of the reference's shape: the header, the checks, the trap, the helpers and step 0).

**Reference:** `code/deploy/07-restart-test.sh:15-17` (strict mode, source, check), `:19-22` (the `psql` check), `:23` (extension), `:25-28` (server FQDN, password, token), `:30-36` (check 0a: the api must be internal), `:38-41` (the trap and the `--min-replicas 1` call), `:43-47` (`run_sql`), `:49-52` (`active_revision`), `:54-57` (`replica_names`), `:59-74` (`wait_for_api`, now Healthy and Running), `:76-82` (step 0 and the table check).

**Concepts to look up:** `command -v psql`, `psql "host=... port=... dbname=... user=..." --no-psqlrc --quiet --tuples-only --no-align --command`, `PGPASSWORD`, `PGSSLMODE=require`, `trap ... EXIT`, `az containerapp update --min-replicas`, `az containerapp revision list --query "[?properties.active].properties.healthState | [0]"` and `runningState`, `az containerapp replica list --revision ... --query "[].name"` (check the flags with `--help`), `information_schema.tables`, `seq 1 12`, `local attempt health running`.

**Concept questions before coding:**
1. Why does `run_sql` set `PGPASSWORD` in front of `psql` and not as an argument?
2. Why does the script keep one api replica during the test?
3. Why does the health wait check the revision and not `/health`?

<details><summary>Answer key (tutor only)</summary>

1. The password goes into the environment of that one process. An argument would show in the process list (ADR-002).
2. Scale to zero means no replica runs until a request arrives, and the api has no public address to send one. One replica starts it. The tables must already exist (the seed, stage 9.1).
3. The api is private, so the laptop cannot call `/health`. The revision's `healthState` reports the same probe result from inside the platform (ADR-004).

</details>

**Pseudocode:**
1. Header, strict mode, source, `require_set`.
2. Check `psql` with `command -v psql`. If it is missing, print the install command and exit 1.
3. Add the containerapp extension with `--upgrade --yes`.
4. Read the server's FQDN with `az postgres flexible-server show --query fullyQualifiedDomainName -o tsv`. Read `pg-admin-password` into `PG_PASSWORD`.
5. Build the token as `restart-` plus a UTC timestamp.
5a. Read `properties.configuration.ingress.external`. If it is not `false`, print FAIL and `exit 1` before any change (lines 28 to 34).
6. Set the exit trap to `az containerapp update ... --min-replicas 0`, with `|| true`. Then run `az containerapp update ... --min-replicas 1`.
7. Define `run_sql`: set `PGPASSWORD` and `PGSSLMODE` for `psql`, pass the connection string and `--command "$1"`. Define `active_revision` (the active revision's name) and `replica_names REVISION` (sorted replica names).
8. Define `wait_for_api`: 12 attempts of reading `healthState` and `runningState` from the active revision, sleeping 10 seconds each. Return only when both say `Healthy` and `Running`. After the loop, print FAIL to stderr and `exit 1`.
9. Print the step-0 line, call `wait_for_api`, and count the `products` and `stock_movements` tables with `information_schema.tables`. A count other than 2 is a FAIL.

**Learner writes:**
- Header, strict mode, source, `require_set`.
- The `psql` check.
- The extension line, the FQDN and password reads, and the token.
- The trap, and the `--min-replicas 1` call.
- `run_sql` and `wait_for_api`.
- The step-0 echo and call.

**Review checklist (tutor):**
1. The password is read into a variable only, and never echoed. `PGPASSWORD` is set only for the `psql` command.
2. The trap runs on EXIT, and it uses `|| true` so a failed update does not hide the real error.
3. `run_sql` takes the query from `$1` and passes it with `--command`.
4. `wait_for_api` reads `healthState` and `runningState` from the active revision (lines 57 to 72), and it exits 1 after the last attempt.
5. There is no `az postgres flexible-server execute` and no `--admin-password` anywhere in the script.
6. The external-ingress check (lines 28 to 34) comes before the trap, so a public api stops the run without touching `min-replicas`.

**Common mistakes:**
- `psql` not installed. Stage 0.2 showed the install.
- Reading only `healthState`. A revision can be Healthy with no replica running, so both fields are checked.
- The trap placed after the `--min-replicas 1` call. A failure in between would then leave one replica running.
- Waiting on `curl` to the api FQDN. It does not resolve from a laptop, so the loop always fails.
- `seq` bounds wrong, so the loop runs once.

**Verify:** `bash -n code/deploy/07-restart-test.sh` prints nothing and exits 0. It checks syntax and runs nothing. After a full run, `az containerapp show --name "$API_APP" --resource-group "$RG_NAME" --query properties.template.scale.minReplicas -o tsv` prints `0`.
Teardown: the api runs for the test (one replica). End with `bash code/deploy/99-teardown.sh` if the group still exists.

**Known reference issues:**
- Fixed in the 27 Nov fix pass: the old script used `az postgres flexible-server execute --admin-password`, which put the password on the command line, and it called `/health` on the public address.
- The revision check is a proxy (ADR-004). A fresh replica can report the old state for a short time, which is why stage 7.2 waits 20 seconds after the restart.
- Scale changes may create a new revision. The trap restores `min-replicas` to 0.

**Recall questions after the stage:**
1. Why does the health wait come before the marker write?
2. Why does the trap exist, and what happens if it is missing?
3. Why check `healthState` and not `/health` here?

<details><summary>Answer points (tutor only)</summary>

1. Must say: the seed creates the tables, not the api, so this script stops with a message until stage 9.1 has run.
2. Must say: without it, one replica keeps running after the test and bills. The trap restores 0 on success and on FAIL.
3. Must say: the api is private, so `/health` is not reachable from the laptop. The revision state is the platform's view of the same probe.

</details>

**Done when:** `bash -n` passes, the learner has explained the trap and the wait, and the learner has checked that `psql` is installed.

### Stage 7.2: Marker row, restart, read back

**Goal:** the script writes a marker product and movement with `psql`, reads it back before the restart, records the replica names, restarts the active revision, waits, checks that the replica names changed, reads the row back once more, and prints PASS or FAIL.

**Files the learner creates or edits:** `code/deploy/07-restart-test.sh` (lines 82 to 124 of the reference's shape).

**Reference:** `code/deploy/07-restart-test.sh:84-88` (the two inserts), `:90-94` (the check before), `:96-103` (replica snapshot, revision read and restart), `:105-112` (sleep, wait, and the replica-name check), `:114-125` (the read-back, the count and product checks), `:126` (PASS). Models: p15 `app/db/models.py:21-29` (Product), `:32-39` (StockMovement).

**Concepts to look up:** `INSERT ... ON CONFLICT (sku) DO NOTHING`, foreign key `stock_movements.sku` to `products.sku`, `az containerapp revision list --query "[?properties.active].name | [0]" -o tsv`, `az containerapp replica list --revision ... --query "[].name" -o tsv | sort` (check the flags with `--help`), `az containerapp revision restart --revision`, `[[ "$x" == *"$TOKEN"* ]]`, `count(*)`, `[[ -z ... ]]`, `sleep`.

**Concept questions before coding:**
1. Why must the product row exist before the movement row?
2. Why check before the restart as well as after?
3. Why sleep 20 seconds before the second wait?

<details><summary>Answer key (tutor only)</summary>

1. The foreign key requires it (p15 `app/db/models.py:34`).
2. The before check proves the write landed. Without it, a missing row could look like a restart failure, or a test could pass for the wrong reason.
3. The old replica needs time to stop. Without the sleep, `healthState` can still show the old replica's Healthy state, and the check passes too early. The row read-back is still the proof.

</details>

**Pseudocode:**
1. Insert the product `RST-001` with all six columns, `ON CONFLICT (sku) DO NOTHING`. Discard the output.
2. Insert a movement for `RST-001` with `qty_change` 1 and `reason` set to the token.
3. Query the movement by reason. If the token is not in the output, print FAIL with a firewall hint to stderr and `exit 1`.
4. Read the active revision name. Record its replica names (`replica_names`). If there are none, FAIL.
5. Restart the revision with `--revision`.
6. Sleep 20 seconds, call `wait_for_api`, then read the replica names again. If they are the same as before, FAIL: the restart did not start a new replica.
7. Read the marker row by reason, then count the movement rows and the product row. The token must appear, the movement count must be 1, and the product count must be 1. Otherwise FAIL.
8. Print `PASS: <token> survived the restart.` and the rest of the line. Otherwise print FAIL to stderr and `exit 1`.

**Learner writes:**
- The two inserts, with output discarded.
- The before check and its FAIL branch.
- The replica snapshot, the revision read and the restart.
- The sleep, the wait call and the replica comparison.
- The after check, the count check, with its PASS and FAIL branches.

**Review checklist (tutor):**
1. The product insert has six columns: `sku`, `name`, `supplier`, `unit_cost`, `reorder_point`, `order_quantity` (p15 `app/db/models.py:22-27`).
2. The movement insert has `sku`, `qty_change`, `reason`.
3. Every FAIL branch goes to stderr and `exit 1`.
4. The restart passes `--revision`, not only the app name.
5. The replica comparison (lines 106 to 110) runs after the wait, not before it.
6. The PASS line contains the token (line 124).

**Common mistakes:**
- A replica comparison that runs before the wait. It compares the old state with itself.
- The count check using `=` in bash instead of `!=` inside `[[ ]]`, so the test always passes.
- A missing column such as `name`. The insert fails.
- The restart without the revision name. The command errors.
- `reason` longer than 64 characters (p15 `models.py:36`). The token is 24, so this is only a risk if the learner changes the prefix.
- Reading the marker back from a different database than the one the api uses. Both use `$PG_DB`.

**Verify:** `bash code/deploy/07-restart-test.sh` prints `PASS: restart-... survived the restart.` and `echo $?` prints `0`. If the before check fails, check the firewall rule for `MY_PUBLIC_IP` (phase troubleshooting table in `docs/PHASES.md`).
Teardown: the restart, the running api and the database bill while they run. End with `bash code/deploy/99-teardown.sh`.

**Known reference issues:**
- A first run on an empty database waits for table creation (stage 7.1).
- The script leaves the marker rows in place. That is by design, but they show in product lists.

**Recall questions after the stage:**
1. What does the restart test prove?
2. What does it not prove?
3. Why use a token in `reason`?

<details><summary>Answer points (tutor only)</summary>

1. Must say: the row is in PostgreSQL, not in the container, so it survives a revision restart.
2. Must say: backups, high availability, or a restore. It is one restart on one server.
3. Must say: it makes the row unique to this run, so old rows do not confuse the check.

</details>

**Done when:** the script prints PASS with exit code 0, `minReplicas` reads `0` afterwards, and the learner ended with teardown.

### Phase 7 end: Evidence Ledger and senior questions

**Evidence Ledger prompt.** Ask the learner to report *Ran & Passed* (the script's output and exit code, and the `minReplicas` value after it), *Read statically* (the trap and the `psql` call), and *Untested* (the FAIL branches, which were not forced to run).

Four senior interview questions:
1. What does the restart test prove, and what does it not?
2. Why check before the restart?
3. Why does the test change `min-replicas`, and how is that undone when the test fails?
4. How would you run this test in a pipeline?

<details><summary>Answer hints (tutor only)</summary>

1. Durability of the row; not backups or failover.
2. A PASS must mean the write was real, not that a missing row was missed.
3. The trap restores 0 on every exit. A pipeline would also need a cleanup step, in case the runner dies before the trap.
4. In p18, with secrets from the platform (Key Vault through a federated identity), not from a shell on a laptop.

</details>

Critique every answer bluntly after the learner gives it. Name what is missing and what would fail first in production.

## Phase 8: Teardown and proof (99-teardown.sh)

Delivers: a teardown that deletes the whole group only after the learner types its name, and a proof that nothing is left. Done when: `az group exists --name "$RG_NAME"` prints `false` and the stage 8.3 checks show nothing for this project.

### Stage 8.1: Typed confirmation

**Goal:** the script shows what it will delete, reads a typed name, and stops without deleting when the name does not match.

**Files the learner creates or edits:** `code/deploy/99-teardown.sh` (lines 1 to 13 of the reference's shape).

**Reference:** `code/deploy/99-teardown.sh:1-6` (header, source, checks), `:8` (warning), `:9-13` (read and compare).

**Concepts to look up:** `read -r -p`, `[[ "$typed" != "$RG_NAME" ]]`, `>&2`, `exit 1`.

**Concept questions before coding:**
1. Why an exact match and not a yes or no?
2. Why `read -r`?

<details><summary>Answer key (tutor only)</summary>

1. The learner must read and type the target, which blocks a stray keypress (DESIGN section 9, teardown row).
2. Without `-r`, backslashes in the input are interpreted.

</details>

**Pseudocode:**
1. Header, strict mode, source, `require_set`.
2. Print that the group and everything in it will be deleted, and that this cannot be undone.
3. Read a typed line into `typed`.
4. If it differs from `$RG_NAME`, print that nothing was deleted to stderr, and `exit 1`.

**Learner writes:**
- Header, strict mode, source, `require_set`.
- The warning and the prompt.
- The comparison and the exit.

**Review checklist (tutor):**
1. The comparison is exact, with `!=` inside `[[ ]]`.
2. The mismatch exits 1 before any `az` call.
3. The message says nothing was deleted.
4. `require_set` runs first, so a placeholder name cannot match.

**Common mistakes:**
- Using `-eq` or `==` loosely. Check against `99:10`.
- The `az group delete` written above the check.
- No `require_set`. An empty `RG_NAME` could match an empty input.

**Verify:** run `bash code/deploy/99-teardown.sh` and type a wrong name. It prints `The name did not match. Nothing was deleted.` and exits 1. Then `az group exists --name "$RG_NAME"` still prints `true` if the group exists.
Teardown: this stage deletes nothing. The next stage ends the project.

**Known reference issues:** none.

**Recall questions after the stage:**
1. What does a wrong name do?
2. Why `require_set` here?
3. Why does the script print the warning first?

<details><summary>Answer points (tutor only)</summary>

1. Must say: exit 1 with no Azure call, so nothing is deleted.
2. Must say: a placeholder name must never match an empty or placeholder input.
3. Must say: the learner sees the target before the decision.

</details>

**Done when:** the wrong-name run exits 1 without deleting.

### Stage 8.2: Delete and confirm zero

**Goal:** after a matching name, the group is deleted, and the learner can prove it.

**Files the learner creates or edits:** `code/deploy/99-teardown.sh` (lines 15 to 17).

**Reference:** `code/deploy/99-teardown.sh:15` (`az group delete --yes`), `:16` (echo), `:17` (Key Vault soft-delete note).

**Concepts to look up:** `az group delete --name --yes`, `az group exists --name`, Key Vault soft delete (90 days), `az keyvault purge --name`.

**Concept questions before coding:**
1. Why is the group the teardown unit?
2. Why does the Key Vault name survive the delete?

<details><summary>Answer key (tutor only)</summary>

1. It is the single boundary that holds every billable resource (DESIGN D8).
2. Soft delete keeps the name reserved for 90 days. Purge is a separate, deliberate step.

</details>

**Pseudocode:**
1. After the name matches, delete the group with `--yes`.
2. Echo that the group was deleted.
3. Echo the Key Vault soft-delete note with the vault name.

**Learner writes:**
- The delete line.
- The two echo lines.

**Review checklist (tutor):**
1. The delete comes after the comparison.
2. `--yes` is present, so the command does not ask a second time.
3. The script does not purge the vault. Purge is a manual choice.
4. The note names the vault.

**Common mistakes:**
- The check passes but the learner expects an instant delete. It runs in the background (phase 8 troubleshooting in `docs/PHASES.md`).
- Re-running 03 after teardown fails on the reserved vault name. Purge or rename.

**Verify:** after the run, `az group exists --name "$RG_NAME"` prints `false`. Wait several minutes if it prints `true`. The next day, Cost Management shows no new daily spend for the group (DESIGN section 11).
Teardown: this stage is the teardown. Record the result in your notes.

**Known reference issues:** none.

**Recall questions after the stage:**
1. Why is `az group exists` the proof?
2. Why does the Key Vault name stay reserved?
3. What does the next-day cost view prove?

<details><summary>Answer points (tutor only)</summary>

1. Must say: it reads the group's state from Azure, not from the command's output.
2. Must say: soft delete keeps the name for 90 days.
3. Must say: that charges stopped, which the delete alone does not show.

</details>

**Done when:** `az group exists` prints `false` and the learner has noted the next-day cost check.

### Stage 8.3: Prove nothing is left

**Goal:** the learner runs each check in the site's "prove nothing is left" list for Azure, reads the output, and records what legitimately remains.

**Files the learner creates or edits:** none. The notes go in the learner's notebook.

**Reference:** no reference code (these are commands). `docs/PHASES.md` "Quick reference" and `docs/DESIGN.md` section 0 rows S52 to S55.

**Concepts to look up:** `az group list --query "[?name=='$RG_NAME'].name" -o tsv`, `az postgres flexible-server list --query "[].name" -o tsv`, `az containerapp list --query "[].name" -o tsv`, `az acr list --query "[].name" -o tsv`, `az keyvault list-deleted --query "[].name" -o tsv`, `az logout`, soft delete.

**Concept questions before coding:**
1. Why is "I deleted it" not the same as proof?
2. What is the difference between a deleted vault and a soft-deleted vault?
3. Which items can remain without billing, and which one needs a decision?

<details><summary>Answer key (tutor only)</summary>

1. The list shows the state at the moment of checking. "I deleted it" is a memory of a command.
2. A soft-deleted vault has been removed from the group but keeps its name for 90 days. It can be recovered or purged.
3. Resource providers and the learner's account are free. The soft-deleted vault keeps its name, so a decision is needed before the name is reused: purge it, or wait.

</details>

**Pseudocode:**
1. Run `az group exists --name "$RG_NAME"`. It prints `false`.
2. Run `az group list --query "[?name=='$RG_NAME'].name" -o tsv`. It prints nothing.
3. Run `az postgres flexible-server list --query "[].name" -o tsv` and look for `$PG_SERVER`. It is absent.
4. Run `az containerapp list --query "[].name" -o tsv` and `az acr list --query "[].name" -o tsv`. Neither lists `$API_APP`, `$WEB_APP` or `$ACR_NAME`.
5. Run `az keyvault list-deleted --query "[].name" -o tsv`. The `$KV_NAME` vault may be listed as soft-deleted. Record it.
6. Decide, and write down, what remains: the free resource providers, the learner's account, and the soft-deleted vault.
7. If the course-only access key or account was used only for this, deactivate it, or run `az logout`.

**Learner writes:**
- The seven commands, typed by hand.
- A short list of what each returned: empty, or the soft-deleted name.

**Review checklist (tutor):**
1. Every check is run, not copied from the notes.
2. The learner can say which lines are empty and why, and which one is the soft-deleted vault.
3. The learner does not claim "nothing is left" while `$KV_NAME` is still listed as active, not soft-deleted.
4. The next-day cost view is on the list.

**Common mistakes:**
- Checking only `az group exists` and calling it done. The other checks show the services themselves.
- Reading the soft-deleted vault as "still billing". Explain soft delete.
- Forgetting the next-day cost check (DESIGN section 11).

**Verify:** the learner pastes the outputs of the seven commands into their notes. Pass: no active resource with this project's names, and the soft-deleted vault is recorded.
Teardown: none. This stage only reads.

**Known reference issues:** none. Other projects in the same subscription will show in the lists. Filter by name.

**Recall questions after the stage:**
1. Why check each service, when the group is gone?
2. What does a soft-deleted vault cost?
3. What is the learner's next decision?

<details><summary>Answer points (tutor only)</summary>

1. Must say: a list of services shows what really exists, not what the delete was supposed to remove.
2. Must say: no compute or storage charge is documented for it here; check the current billing on the day, and it keeps its name for 90 days.
3. Must say: purge the vault if the name is needed, or leave it until the 90 days pass.

</details>

**Done when:** the learner has run the seven commands and written the list of what remains, and the next-day cost check is on the calendar.

### Phase 8 end: Evidence Ledger and senior questions

**Evidence Ledger prompt.** Ask the learner to report *Ran & Passed* (the wrong-name test and the `az group exists` output, and the stage 8.3 outputs), *Read statically* (the script's comparison and delete lines), and *Untested* (the next-day cost view, which is only checked the day after).

Four senior interview questions:
1. What does forgetting teardown for a month cost?
2. Why does a vault name survive deletion?
3. Why a typed name and not a yes or no?
4. What proves teardown worked?

<details><summary>Answer hints (tutor only)</summary>

1. PostgreSQL B1ms billing for the month (DESIGN section 11), plus the registry's daily fee.
2. Soft delete, 90 days.
3. The learner reads the target before they type it.
4. `az group exists` prints `false`, the stage 8.3 lists are empty, and the next-day cost view shows no new charges.

</details>

Critique every answer bluntly after the learner gives it. Name what is missing and what would fail first in production.

## Phase 9: Extra. Seed, first check and the classroom experiment (manual)

Delivers: p15's fictional seed in the Azure database, the least-privilege logins (stage 9.1), the five-minute check with fixture numbers, the check from inside the web container, and the restart experiment with a visible change. Done when: `products` has 3 rows, the two logins exist, the five answers match the numbers below, and the inside check returns HTTP 200 with a `tools_called` list. **Reference code not written.** These are commands the learner runs by hand.

### Stage 9.1: Seed the database, then create the least-privilege logins

**Goal:** the three fictional products and their opening stock are in the Azure database, loaded by p15's loader with the admin login (`SEED_DATABASE_URL`, built from `pg-admin-password`, never printed or saved). Then the two logins exist, `inventory_app` (the api) and `inventory_retention` (the retention job), with only the grants in p15's `scripts/least_privilege.sql`. The api's `database-url` uses `inventory_app`, so the api cannot work until this stage has run.

**Files the learner creates or edits:** none in this project. The learner's p15 copy is read, not changed. Script 09 (`code/deploy/09-least-privilege.sh`, written 28 Nov) reads p15's SQL file through `APP_CODE_DIR` and does not copy it.

**Reference:** p15 `code/app/db/seed.py:1-5` (usage and idempotence), `:22` (default CSV path), `:40-57` (`load_seed`). Fixture: p15 `code/tests/fixtures/inventory_seed.csv` (3 data rows: `SKU001` Widget A, `SKU002` Widget B, `SKU003` Gadget X). `code/deploy/09-least-privilege.sh:16-20` (SQL file path and check), `:22-26` (FQDN and the three passwords from Key Vault), `:27` (connection target), `:29-35` (table check, which stops until the seed has run), `:37-42` (passwords on stdin, then the SQL file), `:44-45` (unset and message). p15 `scripts/least_privilege.sql` (the grants). `docs/DESIGN.md` section 12 items 5 and 6.

**Concepts to look up:** `az keyvault secret show --query value -o tsv`, `export` in a subshell, `unset`, `python -m app.db.seed <path.csv>`, `python -m venv`, `pip install -r requirements.txt` (p15), `psql` for the count, `SUM(qty_change)`, `CREATE ROLE ... LOGIN PASSWORD`, `GRANT ... ON TABLE`, `REVOKE CREATE ON SCHEMA public FROM PUBLIC`, `psql \set` and `:'name'` quoting, `ON_ERROR_STOP`, `information_schema.tables`, least privilege.

**Concept questions before coding:**
1. Why load the seed with p15's loader and not with a SQL file in this project?
   <details><summary>Answer key (tutor only)</summary>

   The data lives in p15's fixture. Copying it into this project would make two copies. AGENTS.md also asks that seed data not be committed as code.
   </details>

2. Why must `SEED_DATABASE_URL` never be printed or written to a file?
   <details><summary>Answer key (tutor only)</summary>

   It holds the admin password. Read it into a shell variable for one command, and `unset` it after (`03-postgres.sh:75` does the same for the password).
   </details>

3. What does the loader do when you run it twice?
   <details><summary>Answer key (tutor only)</summary>

   It is idempotent: it updates product details, and it adds opening stock only for SKUs with no movements yet (`seed.py:3`).
   </details>

4. Why does the api need `inventory_app` and not the admin login?
   <details><summary>Answer key (tutor only)</summary>

   The admin can drop tables and create roles. A compromised api should only read stock, upsert products and append to `chat_log` (p15 `scripts/least_privilege.sql`, the grant comments).
   </details>

5. Why does the script send passwords on stdin and not with `psql -v`?
   <details><summary>Answer key (tutor only)</summary>

   A `-v name=value` argument shows in the process list. Stdin does not (`code/deploy/09-least-privilege.sh:37-42`).
   </details>

6. Why does the script count three tables first?
   <details><summary>Answer key (tutor only)</summary>

   The grants name the tables, and PostgreSQL refuses a grant on a missing table. The check gives a clear message (`code/deploy/09-least-privilege.sh:29-35`).
   </details>

**Pseudocode:**
Seed part:
1. Create a virtual environment in p15's `code/` folder and install its requirements (not this project's).
2. Read `pg-admin-password` into a shell variable without printing it, then build `SEED_DATABASE_URL="postgresql+psycopg://$PG_ADMIN:<password>@<FQDN>:5432/$PG_DB?sslmode=require"` and export it. Do not use `database-url`: that is the app's login.
3. From p15's `code/` folder, run `python -m app.db.seed tests/fixtures/inventory_seed.csv`.
4. Count the rows with `psql` (the same connection as script 07, with `PGPASSWORD` set in that one command).
5. `unset SEED_DATABASE_URL` and the password variable.

Logins part (run after the seed, because step 9 counts the tables the seed creates):
6. Set the variables from `01-env.sh`, and check `psql` is installed.
7. Find p15's `scripts/least_privilege.sql` under `APP_CODE_DIR`. Stop if it is missing.
8. Read the FQDN and the three passwords from Key Vault.
9. Count `products`, `stock_movements` and `chat_log`. Stop unless the count is 3.
10. Pipe two `\set` lines and the SQL file into `psql` with `ON_ERROR_STOP=1`.
11. Unset the variables.

**Learner writes:**
- Seed: nothing in the repo. Commands typed in the shell only (venv, export, loader, count, unset).
- Logins: nothing in the repo. Run `09-least-privilege.sh`, then check the grants below.
- Teaching-tip exercise (after the verify): write down which login the api, the web app and the retention job each use.

**Review checklist (tutor):**
1. The learner read `pg-admin-password` from Key Vault, and did not paste it.
2. The count is 3, and `unset SEED_DATABASE_URL` was run. Your IP is still in the firewall (`MY_PUBLIC_IP`), or the loader cannot connect.
3. The SQL is read from `APP_CODE_DIR`, not a copy (`09-least-privilege.sh:16`).
4. Passwords never follow `-v` or appear in `--command` (`:39-40`).
5. The count check runs before the SQL (`:32-35`).
6. The script says it is not idempotent (`:6`).

**Common mistakes:**
- Running the loader from this project's folder. The CSV path is then wrong. Run it from p15's `code/`.
- Pasting the URL into a notes file, or skipping `unset`. The URL holds the admin password. Tell the learner to delete any copy and to unset the variable.
- Running 09 before the seed (spot: `FAIL: found 0 of 3 tables`), or running it twice (spot: `role "inventory_app" already exists`; drop both roles by hand first).
- Using `database-url` for the seed. The seed uses the admin login.

**Verify:**
- Seed: `SELECT count(*) FROM products;` returns `3`. `SELECT sku, sum(qty_change) FROM stock_movements GROUP BY sku ORDER BY sku LIMIT 2;` shows `SKU001` at `100` and `SKU002` at `40`. Use the same `psql` command as script 07, with the password set only for that command.
- Logins: run `bash code/deploy/09-least-privilege.sh` and read the last line. With the admin login, `\du inventory_*` lists both roles. As `inventory_app`, `INSERT INTO stock_movements ...` must fail with "permission denied", and `INSERT INTO chat_log ...` must work.
Teardown: the database bills while it exists. End with `bash code/deploy/99-teardown.sh` when you are done with the project.

**Known reference issues:**
- Seed: none in code. The loader is p15's. Its fixture has 3 fictional SKUs, `SKU001` to `SKU003`.
- Logins: no schedule runs the retention job. Script 07 still uses the admin login (DESIGN section 12 item 5).

**Recall questions after the stage:**
1. Why is the seed not in this project?
2. Why is the loader safe to run twice?
3. Why must the URL be unset afterwards?
4. Which login does `database-url` hold, and which secret holds its password?
5. Why can the api not write `stock_movements`?
6. What does the script do if the tables are missing?

<details><summary>Answer points (tutor only)</summary>

1. Must say: the data belongs to p15, and copies drift apart.
2. Must say: it updates details, and it adds opening stock only for SKUs with no movements.
3. Must say: the password is inside the URL, and the shell should not keep it.
4. Must say: `inventory_app`; the secret `inventory-app-db-password` (`code/deploy/03-postgres.sh:48`, `:74`).
5. Must say: the app role has SELECT only on `stock_movements` (p15 grants).
6. Must say: it stops before any grant with "Run the seed (stage 9.1) first".

</details>

**Done when:** the count is 3, `SKU001` sums to 100, and the learner has unset the URL. The script prints its "Roles created" line, `\du` shows both roles, and the `stock_movements` insert as `inventory_app` fails with "permission denied".

### Stage 9.2: The five-minute check and the test from inside

**Goal:** the learner asks the five questions in the web app, and checks the answer with the reply's `tools_called` list from inside the web container.

**Files the learner creates or edits:** none.

**Reference:** p15 `code/app/api.py:65-72` (the `/chat` route: request `message`, reply `reply` and `tools_called`). p15 `code/app/agent/tools.py:62` (`check_stock`), `:73` (`low_stock_items`), `:83` (`draft_reorder`), `:108` (`calculate_reorder`). Fixture rows: p15 `code/tests/fixtures/inventory_seed.csv` line 2 (`SKU001`: 100 on hand, reorder point 90) and line 3 (`SKU002`: 40 on hand, reorder point 55, order quantity 55). `DESIGN.md` section 10 (the expected numbers).

**Concepts to look up:** `az containerapp exec --name --resource-group --command`, the `INVENTORY_API_URL` and `INVENTORY_API_KEY` environment variables in the web container, `urllib.request` (standard library, so the web image needs nothing extra), `json.dumps`, the `X-API-Key` header.

**Concept questions before coding:**
1. Why check the numbers and the `tools_called` list, and not the exact wording of the reply?
2. Why is `az containerapp exec` useful here, and what does it expose?
3. Why does the inside check use the standard library and not `httpx`?

<details><summary>Answer key (tutor only)</summary>

1. The model writes the wording, and the wording varies. The numbers come from the database, and `tools_called` shows which tools ran, so both can be checked exactly.
2. It opens a shell inside the web container, in the same environment as the api. It exposes what the container can read, including `INVENTORY_API_KEY`, so the session is sensitive.
3. The web image has `httpx`, but the standard library is always there, so the one-liner works without a change to the image.

</details>

**Pseudocode:**
1. Open the web URL. Ask: "How many units of SKU001 are on hand?" Expect 100. Ask: "Should I reorder SKU001?" Expect no reorder, about 1 day to go, because 100 is above the reorder point of 90.
2. Ask: "Should I reorder SKU002?" Expect a reorder of 55 units, because 40 is below the reorder point of 55.
3. Ask: "Inventory is 50, demand is 8 a day, lead time is 5 days. What do I do?" Expect the reply to use `calculate_reorder` and not the database (`tools_called` should not include `check_stock`).
4. Inside the web container, call `/health` with `urllib` against `INVENTORY_API_URL`.
5. Inside the web container, POST `{"message": "How many units of SKU001 are on hand?"}` to `INVENTORY_API_URL/chat` with the `X-API-Key` header. Read `reply` and `tools_called`.

**Learner writes:**
- Nothing in the repo. The learner types the questions in the chat, and runs the one-liner from a shell.

**Review checklist (tutor):**
1. The learner expected 100 for `SKU001`, and a reorder of 55 units for `SKU002`, before asking.
2. The inside check returns the reply and `tools_called`, and the status is 200.
3. The learner knows that the api answered only because the web app called it from inside.
4. The learner did not print `INVENTORY_API_KEY` to the screen.

**Common mistakes:**
- Looking for `FX-` codes. The fixture uses `SKU001` to `SKU003`, the same SKUs and numbers as the course page.
- Quoting problems in the `az containerapp exec` command. Open an interactive shell with `--command /bin/sh` and type the Python there.
- A cold start on the first question. Wait for it. The api starts on demand.

**Verify:** the five chat answers match the numbers above. The inside check:
`az containerapp exec --name "$WEB_APP" --resource-group "$RG_NAME" --command "python -c \"import os,json,urllib.request as u; r=u.Request(os.environ['INVENTORY_API_URL']+'/chat', data=json.dumps({'message':'How many units of SKU001 are on hand?'}).encode(), headers={'Content-Type':'application/json','X-API-Key':os.environ['INVENTORY_API_KEY']}); print(u.urlopen(r, timeout=90).read().decode())\""`
prints a JSON object with `reply` and `tools_called`. Untested: the quoting in this one-liner is the likeliest failure, so the interactive shell is the fallback.
Teardown: the apps bill while awake. End with `bash code/deploy/99-teardown.sh` only when the project is finished.

**Known reference issues:**
- The exact output of `az containerapp exec` is not verified. Check the flags with `--help` on the day.
- The reply text varies from run to run. Judge it by the numbers and `tools_called`.

**Recall questions after the stage:**
1. Why check numbers and `tools_called` rather than the words?
2. What can `az containerapp exec` reach?
3. Why is `SKU002` a good test question?

<details><summary>Answer points (tutor only)</summary>

1. Must say: the wording is the model's; the numbers and the tool list come from the system and can be checked exactly.
2. Must say: the container's environment, including its secrets, so use it only in your own environment.
3. Must say: it is below its reorder point of 55, so the right answer is a reorder of 55 units, and the seed makes the expected numbers certain.

</details>

**Done when:** the five answers match, and the inside check returns a reply with `tools_called`.

### Stage 9.3: The classroom experiment, change stock and restart

**Goal:** a visible change survives an api restart. The learner adds a stock movement for `SKU002`, restarts the api revision, and sees the new stock level in the chat.

**Files the learner creates or edits:** none.

**Reference:** p15 `code/app/db/models.py:30-37` (`StockMovement`: `sku`, `qty_change`, `reason`), p15 `code/app/db/repository.py:1` and `:39` (stock on hand = `SUM(stock_movements.qty_change)`). Script 07 stage 7.2 (the same restart, with a marker row).

**Concepts to look up:** `INSERT INTO stock_movements (sku, qty_change, reason)`, `SUM` by SKU, `az containerapp revision restart --name --resource-group --revision`, the active revision name.

**Concept questions before coding:**
1. Why add a movement and not change a stock column?
2. What does this experiment show that stage 7.2 did not?
3. Why does the experiment use `psql` and not the chat?

<details><summary>Answer key (tutor only)</summary>

1. Stock on hand is the sum of the ledger, so one new row changes the answer. A stored column would need a separate update, and it could drift (p15 `models.py:1-4`).
2. That the change made from outside the container, in PostgreSQL, is what the chat reads after a restart. Stage 7.2 proved the row survives; this stage shows the business answer changes.
3. p15 has no write endpoint (ADR-002 in p15: the app has no write tool). The database is the only place a stock change can be made.

</details>

**Pseudocode:**
1. Before the change, ask "How many units of SKU002 are on hand?" Expect 40.
2. Insert a movement of +36 for `SKU002` with the reason `classroom-restart`, with `psql` and `PGPASSWORD` set for that command only.
3. Restart the active api revision (the same command as in stage 7.2).
4. Wait for the api to be Healthy again, then ask the same question. Expect 76.
5. Ask "Should I reorder SKU002?" Expect no reorder, because 76 is above the reorder point of 55.

**Learner writes:**
- One `INSERT` in `psql`. No files.

**Review checklist (tutor):**
1. The learner read 40 before the change.
2. The insert uses `qty_change` 36, and the `reason` names the experiment.
3. The restart used `--revision`, and the learner waited for Healthy.
4. The answer after the restart is 76.

**Common mistakes:**
- Updating `products` instead of adding a movement. The on-hand number does not change.
- Asking the question too early after the restart, while the api is still starting. Wait for Healthy.
- A `psql` firewall error. Your IP changed. Add a rule (phase troubleshooting table).

**Verify:** the on-hand answer is 40, then 76 after the restart. Optional cleanup of the experiment row (ask the learner first): `DELETE FROM stock_movements WHERE reason = 'classroom-restart';` (this removes the row; confirm with the learner before running it, because it is a delete).
Teardown: the database and the api bill while they run. End with `bash code/deploy/99-teardown.sh` when the project is finished.

**Known reference issues:**
- The chat answer's wording varies. Check the number, not the sentence.
- The experiment changes the seeded data. The delete in the verify step is optional, and it asks for the learner's confirmation first.

**Recall questions after the stage:**
1. Why is 76 the expected answer?
2. Why not change `products`?
3. What is the difference between this experiment and stage 7.2?

<details><summary>Answer points (tutor only)</summary>

1. Must say: 40 on hand plus 36 received is 76.
2. Must say: stock on hand is computed from the movements, so the product row is not the place for a stock change.
3. Must say: stage 7.2 proves the row survives a restart; this one shows the business answer survives it, through the app.

</details>

**Done when:** the answer reads 76 after the restart and the learner can say why it is 76 and not 40.

### Phase 9 end: Evidence Ledger and senior questions

**Evidence Ledger prompt.** Ask the learner to report *Ran & Passed* (the row count, the five chat answers and the inside check, with their outputs), *Read statically* (p15's seed loader and `/chat` route), and *Untested* (the `az containerapp exec` one-liner, which was not run before this phase).

Four senior interview questions:
1. Why load the seed by hand, and what would a script add?
2. Why judge a model's reply by numbers and `tools_called`?
3. What does `az containerapp exec` give an attacker, and how do you limit it?
4. How would you test the chat without calling the LLM?

<details><summary>Answer hints (tutor only)</summary>

1. Repeatability and an audit trail, against one more script to maintain. Keep the manual step until the seed is needed in a second environment.
2. The wording is not stable, and the numbers and tool calls are what the system guarantees.
3. Anyone with access to exec can read the container's environment. Limit it with RBAC on the environment, and keep exec sessions short.
4. Offline tests with a fake chat model (`GenericFakeChatModel` or `FakeListChatModel`, as in the course's project rules), so the tool choice and the numbers run without a network call.

</details>

Critique every answer bluntly after the learner gives it. Name what is missing and what would fail first in production.

## Phase 10: Extra. Pause, resume, update and rotate (stages 10.1 to 10.3; 10.3 uses script 10)

Delivers: a pause that stops the database compute, a resume that brings the chat back, a frontend-only and a backend-only rollout, a secret rotation done on both apps, and a second version beside the first. Done when: after a pause the database state reads `Stopped`, after resume it reads `Ready` and the chat answers, and a new image tag makes a new revision. **Reference code not written.**

### Stage 10.1: Pause and resume

**Goal:** the learner pauses the platform to save money, confirms the chat is down, resumes it, and confirms the chat answers again. The learner can explain what keeps billing.

**Files the learner creates or edits:** none.

**Reference:** `docs/DESIGN.md` section 11 (paused cost), section 0 rows S40 to S42 (the site's pause and the Azure difference). `docs/PHASES.md` quick reference (pause and resume commands). ADR-003 (scale to zero, pause).

**Concepts to look up:** `az postgres flexible-server stop --resource-group --name`, `az postgres flexible-server start`, `az postgres flexible-server show --query state -o tsv`, the scale-to-zero behaviour of Container Apps, `az containerapp ingress disable` (check with `--help`; not run here).

**Concept questions before coding:**
1. What keeps billing while the database is stopped?
2. Why do the apps not need a pause command?
3. What happens to the database if you leave it stopped for a long time?

<details><summary>Answer key (tutor only)</summary>

1. The storage and the backup. The compute stops (DESIGN section 11).
2. Container Apps already scale to zero when idle, so they cost almost nothing without a pause. A stopped database is the bigger saving.
3. Azure starts a stopped server again after a set number of days (seven days at the time of writing). Check the current limit on the day, and stop it again if the project waits.

</details>

**Pseudocode:**
1. Stop PostgreSQL with `az postgres flexible-server stop`.
2. Check the state with `az postgres flexible-server show ... --query state -o tsv`. Expect `Stopped`.
3. Ask the chat a question. Expect an error, because the database is down. Note what the learner sees.
4. Start PostgreSQL with `az postgres flexible-server start`. Wait for the state to read `Ready`.
5. Ask the chat the same question. Expect the answer from stage 9.2.

**Learner writes:**
- Nothing in the repo. Commands and notes.

**Review checklist (tutor):**
1. The learner read the state before and after.
2. The learner can say that storage still bills while stopped.
3. The chat answer after resume matches the answer from stage 9.2.
4. The learner noted the seven-day automatic start (and the day's limit).

**Common mistakes:**
- Stopping the database and expecting the apps to show a friendly message. The chat shows a server error.
- Forgetting to start it again before the next class. Put a reminder in the calendar.
- Confusing pause with teardown. Teardown deletes everything; pause keeps the data.

**Verify:** `Stopped` after the stop, `Ready` after the start, and the chat answers after the start.
Teardown: the stopped database still bills for storage. End with `bash code/deploy/99-teardown.sh` when the project is finished.

**Known reference issues:**
- Not run. The exact stop and start output, and the automatic start limit, are to be checked on the day with `--help` and the current Azure docs.

**Recall questions after the stage:**
1. What does pausing save, and what does it not save?
2. Why no pause for the apps?
3. What does the automatic start mean for a pause?

<details><summary>Answer points (tutor only)</summary>

1. Must say: it saves the compute; storage and backup still bill.
2. Must say: the apps scale to zero when idle, so they already cost little.
3. Must say: a paused database starts again on its own after the limit, so a long pause needs a re-stop or a teardown.

</details>

**Done when:** the state reads `Stopped` and then `Ready`, the chat answers after resume, and the learner has written down what keeps billing.

### Stage 10.2: Roll out a change, rotate a secret, run a second version

**Goal:** the learner makes a visible change to the web app, rolls it out with a new image tag, rotates `inventory-api-key` on both apps with script 10 (stage 10.3), and (optionally) runs a second version beside the first.

**Files the learner creates or edits:** none in the repo. The learner changes one visible string in p15's `app/ui.py` in their own copy only, if they want a visible change. The reference is not edited.

**Reference:** `code/deploy/05-build-and-push.sh:22` (the web build), `code/deploy/06-deploy-apps.sh:47` (the revision suffix), `:59-62` (the API update branch with `--set-env-vars`), `:82-84` (the web update branch). `code/deploy/10-rotate-secret.sh:1-83` (rotation, stage 10.3). `docs/adr/ADR-002-key-vault-references-not-env-values.md` (rotation). `docs/PHASES.md` quick reference (redeploy and rotate).

**Concepts to look up:** `docker build -f ... -t ...`, `docker push`, `az containerapp update --image`, `--set-env-vars`, `--revision-suffix` (check with `--help`), `az keyvault secret set --file`, the revision list, a new image tag versus the same tag.

**Concept questions before coding:**
1. Why does a new image tag make a new revision, and what happens when the tag stays the same?
2. Why must both apps restart when `inventory-api-key` is rotated?
3. What must differ between two versions running side by side, and what can they share?

<details><summary>Answer key (tutor only)</summary>

1. The revision follows the template, which includes the image name. A new tag changes it, so a new revision starts. With the same tag and no other change, Azure makes no new revision. Script 06 adds `--revision-suffix` on every update, so the same tag still rolls out. Check with `az containerapp revision list` after the update.
2. Both read the same secret through their own copy of the value. A restart reads the new value. Restarting one app leaves the other with the old key, and the calls between them fail with 401 (p15 `app/api.py:47`).
3. Names must differ: resource group, registry, vault, server, environment, apps and identity (ADR-003 and 01-env.sh). They may share the same Azure subscription and the same region. The data is separate, because each version has its own server.

</details>

**Pseudocode:**
1. Make one visible change in your copy of p15 (for example the page title in `app/ui.py`).
2. Set a new `IMAGE_TAG` (for example `v2`) in your shell, then build and push only the web image: `docker build --platform linux/amd64 -f "$DOCKER_DIR/Dockerfile.web" -t "$ACR_LOGIN/inventory-web:$IMAGE_TAG" "$APP_CODE_DIR"`, then `docker push`.
3. Roll it out with `az containerapp update --name "$WEB_APP" --resource-group "$RG_NAME" --image "$ACR_LOGIN/inventory-web:$IMAGE_TAG"`. Check the revision list for a new name.
4. Rotate the key with `bash code/deploy/10-rotate-secret.sh inventory-api-key` (stage 10.3). Do not write the value by hand.
5. Optional: repeat with a second set of names in `01-env.sh`, and run stages 2 to 7 for it. Delete the first with `99-teardown.sh` when done.

**Learner writes:**
- The one visible change, in the learner's own copy of p15. Nothing in this project.

**Review checklist (tutor):**
1. The learner used a new `IMAGE_TAG` and did not overwrite `v1`.
2. Only the web image was rebuilt, and the update used `--image` with the new tag.
3. The rotation restarted both apps (script 10 output says `Rotation complete`), and the chat answers afterwards.
4. The learner ran script 10, not a hand-written `az keyvault secret set`.
5. For a second version, the learner changed every name in `01-env.sh`, not just one.

**Common mistakes:**
- Re-using `v1` for the new image. The old image loses its label, so a rollback needs the old tag to still exist (Part 3 fixes this with git-SHA tags, which is p18). The suffix makes the revision roll out, but it does not keep the old image.
- Rotating the key on one app only. The calls between the apps fail with 401 until both match.
- Second version with the same `KV_NAME` or `ACR_NAME`. Names are global, so the create fails.

**Verify:** the new revision name appears in `az containerapp revision list --name "$WEB_APP" --resource-group "$RG_NAME" --query "[].name" -o tsv`. The visible change shows in the browser. The chat answers after the rotation.
Teardown: a second version doubles the cost while both run. End with teardown for each version.

**Known reference issues:**
- Fixed in the 27 Nov open-items pass: a same-tag redeploy now gets a new revision from `--revision-suffix`. The flag is not yet checked with a real `az` run. Test it on the day, with one tag reused on purpose.
- Fixed in the 27 Nov open-items pass: the rotation is in `10-rotate-secret.sh`, not a manual step. It has not been run.

**Recall questions after the stage:**
1. Why a new tag for each release?
2. Why restart both apps after a rotation?
3. What must differ between two versions, and what may be shared?

<details><summary>Answer points (tutor only)</summary>

1. Must say: the new name is what makes the revision change, and it keeps the old image addressable for rollback.
2. Must say: both read the same secret, and each holds its own copy until it restarts.
3. Must say: names and the server must differ; the subscription and the region may be shared.

</details>

**Done when:** the new revision is listed, the rotation is done on both apps, the chat answers, and the learner has written down the names that must differ for a second version.

### Stage 10.3: Day-2 secret rotation with script 10

**Goal:** the learner rotates one secret in Key Vault with `10-rotate-secret.sh`, sees each app get a new revision, and knows which secrets the script does not cover.

**Files the learner creates or edits:** `code/deploy/10-rotate-secret.sh` (the learner's copy, written from the reference only after the learner has tried it). No other file changes.

**Reference:** `code/deploy/10-rotate-secret.sh:17-31` (the `case` that picks the secret and the apps), `:34-44` (`kv_set`, the 600-mode temporary file), `:47` (remember the old version id), `:50` (write the new version), `:52` (read the new id), `:56-59` (new revision per app), `:61-79` (wait until each app is Healthy and Running), `:82` (disable the old version). `docs/DESIGN.md` section 8 (rotation scope) and section 12 items 9 and 10.

**Concepts to look up:** `case ... in ... ;; esac`, `openssl rand -hex 32`, `${VAR:?message}`, `az keyvault secret show --query id -o tsv` (a versioned id), `az keyvault secret set --file`, `az keyvault secret set-attributes --id ... --enabled false` (check with `--help`), `az containerapp update --revision-suffix` (check with `--help`), the Key Vault reference without a version (`keyvaultref:` with no version segment), `"${APPS[@]}"`.

**Concept questions before coding:**
1. Why does the Key Vault reference in the app have no version number, and what does that mean for rotation?
2. Why is the old version disabled only after both apps are Healthy and Running?
3. Why does rotating `inventory-api-key` touch two apps but `azure-api-key` touches one?

<details><summary>Answer key (tutor only)</summary>

1. Without a version, the reference follows the latest version, so a new revision or a restart reads the new value. A pinned version would keep the old value until someone edits the app (ADR-002).
2. If a restart fails, the apps still need the old value. Disabling it too early would take down the running app. Disabling after success stops a leaked old value from working.
3. The web app and the api both hold `inventory-api-key`, and they must match (p15 `app/api.py:47`). Only the api reads `azure-api-key`, because only the api calls the model (`AZURE_API_KEY` is in the api's environment, script 06 lines 37 to 43).

</details>

**Pseudocode:**
1. Read the one argument. If it is not `inventory-api-key` or `azure-api-key`, print the usage line and exit 1.
2. For `inventory-api-key`, make a random value with `openssl rand -hex 32`, and list both apps. For `azure-api-key`, require `AZURE_API_KEY_NEW` in the shell (`${VAR:?message}`), and list only the api.
3. Read the current secret's version id into `OLD_ID`.
4. Write the value through a 600-mode temporary file (`kv_set`). If it fails, stop before any restart.
5. Read the new version id and print it. It contains no value.
6. For each app, `az containerapp update --revision-suffix rot<timestamp>`. Each update starts a new revision that reads the current secret.
7. For each app, poll the active revision's `healthState` and `runningState` up to 12 times, 10 seconds apart. If one never reaches Healthy and Running, print FAIL and exit 1. The old version stays enabled.
8. Disable `OLD_ID` with `set-attributes --enabled false`, and print the apps that were rotated.

**Learner writes:**
- The `case` block with the two secrets.
- The `kv_set` helper, copied from script 03, with its temporary file.
- The old and new version reads.
- The restart loop and the wait loop.
- The final disable and the summary line.

**Review checklist (tutor):**
1. The value is never printed, never passed as `--value`, and never on a command line (`openssl` output goes into a variable).
2. `inventory-api-key` restarts both `API_APP` and `WEB_APP` in the same run (lines 18 to 21).
3. The old version is disabled only after the wait loop passes (line 82 comes after line 79).
4. A failed write stops before any restart (line 50).
5. The script never touches `database-url`, `inventory-app-db-password`, `inventory-retention-db-password` or `pg-admin-password`.

**Common mistakes:**
- Running the script with `inventory-api-key` and then restarting only one app by hand.
- Typing the Foundry key on the command line, so it is saved in shell history. Use `read -rs AZURE_API_KEY_NEW` and `export` it, then `unset` it after the run.
- Expecting zero downtime. There is a short window between the two restarts where the api and the web app disagree (DESIGN section 12 item 10).
- Expecting `database-url` to change. It holds the password of `inventory_app` (`inventory-app-db-password`), which this script does not rotate (DESIGN section 12 item 9).

**Verify:** `bash -n code/deploy/10-rotate-secret.sh` prints nothing and exits 0 (syntax only, nothing runs). After a real run on the learner's own deployment: `az keyvault secret list-versions --vault-name "$KV_NAME" --name inventory-api-key --query "[].{enabled:attributes.enabled,created:attributes.created}" -o table` shows two versions, the older one disabled. Then the chat answers.
Teardown: rotation does not add billable resources. End with `bash code/deploy/99-teardown.sh` when the project is finished.

**Known reference issues:**
- Not run. The `az keyvault secret set-attributes --enabled` and `az containerapp update --revision-suffix` flags are to be checked with `--help` before the first run.
- `database-url` is not rotated. To rotate `inventory-app-db-password`: run `ALTER ROLE inventory_app PASSWORD` as the admin with the new value on stdin (the same method as script 09), write the new value to Key Vault, build the URL the same way as script 03 line 74, call `kv_set database-url`, then restart the api. Not scripted (DESIGN section 12 item 9).
- A `kv_set` failure stops the script before the apps restart, so the old version stays live. That is intended.

**Recall questions after the stage:**
1. Which two apps need the same `inventory-api-key`, and what happens if only one changes?
2. Why does the script print the new version id and not the value?
3. What does disabling the old version protect against?

<details><summary>Answer points (tutor only)</summary>

1. Must say: the web app and the api. A mismatch makes the calls fail with HTTP 401.
2. Must say: the id names the secret version and reveals nothing secret. The value is never printed in any run.
3. Must say: a leaked old value stops working. It is safe to disable only after both apps have restarted on the new one.

</details>

**Done when:** the learner has run `bash -n` on the script, has written down which secrets it covers and which it does not (`database-url`, `inventory-app-db-password`, `inventory-retention-db-password` and `pg-admin-password`), and has explained the 401 window in their own words.

### Phase 10 end: Evidence Ledger and senior questions

**Evidence Ledger prompt.** Ask the learner to report *Ran & Passed* (the database state before and after the pause, the new revision name, the chat answers), *Read statically* (the update branch of 06 and the rotation steps), and *Untested* (the same-tag behaviour, and the second version, which was not run).

Four senior interview questions:
1. What keeps billing while the database is paused?
2. Why a new tag for each release, and what is lost with the same tag?
3. What is the failure if you rotate a shared secret on one app only?
4. Two versions side by side: what do they share, and what must differ?

<details><summary>Answer hints (tutor only)</summary>

1. Storage and backup. Compute stops.
2. The revision and the rollback point. With the same tag, the old image is replaced and the revision may not change (p18 uses git-SHA tags for this).
3. A 401 on the app that was not restarted, so the chat breaks for some users only.
4. They share the subscription and the region. They must differ in every name, and each has its own database.

</details>

Critique every answer bluntly after the learner gives it. Name what is missing and what would fail first in production.

## Phase 11: Extra. Troubleshooting method (manual)

Delivers: a practised four-question method, applied to a fault the learner causes on purpose. Done when: the learner names the failing resource, the revision state, the stop reason and the log line that show the cause, then fixes it. **Reference code not written.**

### Stage 11.1: Break one thing on purpose

**Goal:** a copy of the api deploy step has one deliberate error, and the learner has seen the api revision fail to become Healthy.

**Files the learner creates or edits:** a copy of `code/deploy/06-deploy-apps.sh` in the learner's folder, with one deliberate error. The learner reverts it in stage 11.2.

**Reference:** `code/deploy/06-deploy-apps.sh:32-36` (the secrets array, where the error goes), `:37-43` (the env array, which refers to those names with `secretref:`), `:63-69` (the create). `docs/PHASES.md` "Troubleshooting" (the symptom table).

**Concepts to look up:** `keyvaultref:` and `secretref:`, `az containerapp show --query properties.provisioningState -o tsv`, `az containerapp revision list --query "[].{name:name,active:properties.active,health:properties.healthState,running:properties.runningState}" -o table`, `diff`.

**Concept questions before coding:**
1. Which lines of 06 name the Key Vault secrets, and which lines refer to them by name?
   <details><summary>Answer key (tutor only)</summary>

   `:32-36` build the secrets (a name plus a `keyvaultref:`). `:37-43` use `secretref:` with the same names. A name that matches nothing in Key Vault fails when the revision starts, not when the script runs.
   </details>

2. Why run the deliberate error against a group you do not care about?
   <details><summary>Answer key (tutor only)</summary>

   Running the copy changes the real app in that group. Use a group you can delete with teardown.
   </details>

**Pseudocode:**
1. Copy `code/deploy/06-deploy-apps.sh` into your learner folder.
2. In the copy only, change one secret name in the secrets array to a name that does not exist (for example `database-urll`). Add a comment `# deliberate error` on that line.
3. Run the copy against a group you do not care about.
4. Write down the error message and the name of the revision that failed.

**Learner writes:**
- A copy of 06 with exactly one changed name, marked with the comment.
- Notes: the error message and the failed revision's name.

**Review checklist (tutor):**
1. `diff code/deploy/06-deploy-apps.sh <your copy>` shows exactly one changed line, inside `:32-36`.
2. The error was made on purpose, and the learner knows which line it is.
3. The learner's main 06 is unchanged, and the reference is not edited.
4. The copy was run only against a group the learner can delete.

**Common mistakes:**
- Changing several things at once, so the cause is unclear. Spot it with `diff`.
- Running the copy against the live app's group, which changes the running app. Spot the group name in `$RG_NAME`.
- Editing the file under `excersices/AWS-Capstone-Projects/`. That is the reference, which is read-only. Spot the path.

**Verify:** `diff` as in the review checklist shows one changed line. After the run, the api revision is not Healthy, which is the expected result. Untested: the exact wording of the error, which is checked on the day.
Teardown: the broken revision may keep a replica. End with `bash code/deploy/99-teardown.sh` when the project is finished.

**Known reference issues:** none.

**Recall questions after the stage:**
1. Where does the platform check a Key Vault secret name?
2. Why change one thing at a time?
3. Why keep the broken copy in the learner's folder?

<details><summary>Answer points (tutor only)</summary>

1. Must say: when the revision starts, through the managed identity that reads Key Vault.
2. Must say: one change keeps the cause easy to find.
3. Must say: the reference is an answer key, and the learner's main script stays correct.

</details>

**Done when:** the learner's copy differs from 06 on exactly one line, and the api revision did not become Healthy.

### Stage 11.2: Find it with the four questions and fix it

**Goal:** the learner names the failing resource, the revision state, the stop reason and the log line that show the cause, then reverts the error and confirms the revision is Healthy.

**Files the learner creates or edits:** the learner's copy of `06-deploy-apps.sh` (revert the one line from stage 11.1). The four answers go in the notes.

**Reference:** `docs/PHASES.md` "Troubleshooting" (row: "Revision fails with a Key Vault reference error"). `code/deploy/06-deploy-apps.sh:32-36` (the names to compare against Key Vault).

**Concepts to look up:** `az containerapp show --query properties.provisioningState -o tsv`, `az containerapp revision list` with `healthState` and `runningState`, `az containerapp logs show --type system --tail 50` (check the flag with `--help`), `az containerapp logs show --follow --tail 100`, `az keyvault secret list --vault-name "$KV_NAME" --query "[].name" -o tsv`.

**Concept questions before coding:**
1. Why start with the resource that failed, and not with the logs?
   <details><summary>Answer key (tutor only)</summary>

   The failure's owner is the cheapest place to look. A resource that never started has no application log, so the logs show nothing.
   </details>

2. What does `healthState` tell you that `runningState` does not?
   <details><summary>Answer key (tutor only)</summary>

   `runningState` says whether the revision is provisioned and running. `healthState` says whether its probes pass. A revision can run and still be unhealthy.
   </details>

3. Why read system logs before console logs?
   <details><summary>Answer key (tutor only)</summary>

   System logs show the platform's view: image pulls, secret references, probe failures. Console logs show the application's own output, which exists only after the app starts.
   </details>

**Pseudocode:**
1. Question 1, which resource failed: read the api's `provisioningState`, and the error message from the run in stage 11.1.
2. Question 2, what the revision is doing: list the revisions with their `healthState` and `runningState`.
3. Question 3, why it stopped: read the system log for the api (`--type system`).
4. Question 4, what the code printed: read the console log, if the app ever started. If it never started, say so.
5. Compare the name the log points to with the Key Vault list, then revert the error in your copy.
6. Re-run 06 with the reverted copy, and confirm the revision is Healthy and Running.

**Learner writes:**
- The four answers in the notes: the failing resource, the revision state, the stop reason and the log line.
- The reverted copy of 06 (the stage 11.1 line goes back).

**Review checklist (tutor):**
1. The learner named the failing resource before reading any logs.
2. The learner used `healthState` and `runningState` together.
3. The learner fixed the cause (the secret name), not the symptom. Switching to another secret without knowing why is wrong.
4. The copy matches the reference after the revert (`diff` shows nothing).

**Common mistakes:**
- Reading console logs first and finding nothing. The app never started, so there is nothing to read yet.
- Changing many things at once, so the fix is unclear.
- Skipping the revert, so the copy keeps the error. Spot it: `diff` shows the old name.

**Verify:** after the fix, the revision list shows the api revision as `Healthy` and `Running`. The four answers name the failing secret. `diff` against the reference shows no change. Untested: the exact system log wording and the flag, which are checked on the day.
Teardown: End with `bash code/deploy/99-teardown.sh` when the project is finished.

**Known reference issues:**
- The system log flag is to be checked with `--help` on the day.

**Recall questions after the stage:**
1. What is the first question, and why?
2. What is the difference between `healthState` and `runningState`?
3. When are console logs useful?

<details><summary>Answer points (tutor only)</summary>

1. Must say: which resource failed, because the cause is usually there, and the logs may not exist yet.
2. Must say: `runningState` is provisioning and running; `healthState` is whether the probes pass.
3. Must say: after the app starts, for its own errors and tracebacks.

</details>

**Done when:** the learner has found and fixed the error, and has written the four answers.

### Phase 11 end: Evidence Ledger and senior questions

**Evidence Ledger prompt.** Ask the learner to report *Ran & Passed* (the four answers, with the command outputs), *Read statically* (the 06 secret list the error went into), and *Untested* (the system log flag, which is checked on the day).

Four senior interview questions:
1. Why does the four-question method go from outside in?
2. What does a revision's health state tell you, and what does it hide?
3. Why read system logs before console logs?
4. How would you alert when a revision stops being healthy?

<details><summary>Answer hints (tutor only)</summary>

1. The owner of the failure is the cheapest and most certain place to look. Start at the resource, then the platform, then the app.
2. It is the probe result at one moment. It does not show a slow memory leak or a wrong answer.
3. The platform's events come first, and they exist even when the app never starts.
4. An alert rule on the revision's health, or a log query on the system log, with a notification to the owner.

</details>

Critique every answer bluntly after the learner gives it. Name what is missing and what would fail first in production.

## Phase 12: Extra. Private networking (design only)

Delivers: a one-page design for removing the Azure-services firewall rule and putting the database and the environment on private networking. Done when: the learner can draw the path from the web app to PostgreSQL with no public address, and name the resources they would add. **Reference code not written.** No script changes in this phase.

### Stage 12.1: Draw the current and target paths

**Goal:** the learner has a diagram of today's path from the web app to PostgreSQL, and of the target path with no public address on the database, and can name each hop and its address type.

**Files the learner creates or edits:** a design note in the learner's notebook (Mermaid or on paper). No repo files.

**Reference:** `docs/DESIGN.md` section 12 item 2 (the open question) and section 8 (the firewall rule and the admin login). `docs/adr/ADR-004-private-api-and-revision-check-for-restart-test.md` (the "private endpoint and VNet now" alternative, rejected for this pass).

**Concepts to look up:** VNet integration of a Container Apps environment (the infrastructure subnet; check the flag with `--help`), a delegated subnet for PostgreSQL Flexible Server, a private DNS zone linked to the VNet, a private endpoint for Key Vault (optional), the difference between a private endpoint and VNet integration.

**Concept questions before coding:**
1. What does the Azure-services firewall rule let in?
   <details><summary>Answer key (tutor only)</summary>

   It lets any Azure tenant's service reach the server on the network path. It exists because the apps need a route to the database. Removing it breaks the apps unless the environment is on the same private network as the server.
   </details>

2. Why does the database need its own subnet and a private DNS zone?
   <details><summary>Answer key (tutor only)</summary>

   The server's private address must resolve by name inside the network. A delegated subnet holds the server, and the private DNS zone maps its name to that address.
   </details>

**Pseudocode:**
1. Draw the current path: the web app to the api, inside the environment; then the api to PostgreSQL over the public endpoint with TLS, admitted by the Azure-services rule and your IP rule.
2. Draw the target path: the environment in a VNet, the server in a delegated subnet, a private DNS zone for the server's name, and no public address on the server.
3. Mark each hop as private or public.

**Learner writes:**
- Two diagrams, current and target, in the notebook. No code.

**Review checklist (tutor):**
1. The target path has no public address for the database.
2. The learner names the DNS zone and the subnet delegation.
3. The current path shows the Azure-services rule and the IP rule on the server.
4. Each hop is marked private or public, and the link from the environment to the server is not drawn over the public internet.

**Common mistakes:**
- Calling the private endpoint and VNet integration the same thing. They are different resources.
- Forgetting the DNS zone. The server name then resolves to a public address, or to nothing.

**Verify:** the learner walks the target path aloud, from the chat box to the database row, and names each hop and its address type. Untested: nothing is built.
Teardown: none. This stage creates nothing.

**Known reference issues:**
- No reference code. The subnet, DNS and endpoint flags are to be checked with `--help` and the current Azure docs before any build.

**Recall questions after the stage:**
1. Which hops of the current path are public?
2. Why does the server need a delegated subnet?
3. What does VNet integration give the environment?

<details><summary>Answer points (tutor only)</summary>

1. Must say: the api-to-database hop over the server's public endpoint. The chat box to the web app is public by design.
2. Must say: the server needs a subnet of its own, and delegation gives that subnet to the database service.
3. Must say: the apps get addresses inside the learner's network, so they can reach private addresses.

</details>

**Done when:** both diagrams are drawn, and the learner walks the target path aloud with each hop named.

### Stage 12.2: Decide the change and the proof

**Goal:** the learner has an ordered list of resources to add and the one rule to remove, a decision row for DESIGN section 4, and the checks that prove no public path to the database remains.

**Files the learner creates or edits:** the learner's copy of `docs/DESIGN.md`, one new decision row (D12) in section 4. The order and the proof go in the notebook. No code.

**Reference:** `docs/DESIGN.md` section 4 D5 and D9 (the alternatives), section 8 (the firewall rule). `docs/adr/ADR-004-private-api-and-revision-check-for-restart-test.md` (the rejected alternative).

**Concepts to look up:** a private DNS zone linked to the VNet, the order of changes (network first, rule removal last), the server's public access setting (check the property name with `--help`), `nslookup` or `getent hosts` from inside the web container (check the tool exists in the image before relying on it).

**Concept questions before coding:**
1. In what order do you add the network and DNS, and remove the Azure-services rule?
   <details><summary>Answer key (tutor only)</summary>

   Build the private path first, and check that the name resolves to the private address from inside the environment. Remove the rule last. Removing it first cuts the apps off from the database.
   </details>

2. What does a private endpoint add to cost and to latency?
   <details><summary>Answer key (tutor only)</summary>

   A small hourly fee for the endpoint and the zone, and one extra network hop. The latency is usually small compared with the model call.
   </details>

**Pseudocode:**
1. List the resources to add, in order: the VNet and its subnets, the environment's VNet integration, the delegated subnet and private access for the server, and the private DNS zone with its link to the VNet.
2. Name the one rule to remove (the Azure-services firewall rule). Say that it goes last.
3. Write the decision row D12 for `docs/DESIGN.md` section 4: the alternatives you considered, the one you chose, and why.
4. Write the proof: the server's public access setting is off, and the server name resolves only inside the network.

**Learner writes:**
- The ordered resource list, the proof list, and the D12 decision row. No code.

**Review checklist (tutor):**
1. The order puts the rule removal last.
2. The decision row lists the alternatives, the chosen design and the reason.
3. The proof includes a name-resolution check from inside the network, and a check that public access is off.
4. The learner states the cost and latency effect, and says what breaks during the change (the apps lose the route until the change is complete).

**Common mistakes:**
- Removing the firewall rule before the private path works. The apps then cannot reach the database.
- Writing "more secure" with no cost or latency effect. Ask for the number or the direction of each.

**Verify:** the learner reads the D12 row and the proof list aloud, and says which step breaks the apps if it is done too early. Untested: nothing is built.
Teardown: none. This stage creates nothing.

**Known reference issues:**
- No reference code. The decision is a design-only record.

**Recall questions after the stage:**
1. What does the Azure-services rule let in?
2. What does a private endpoint cost?
3. What proves there is no public path to the database?

<details><summary>Answer points (tutor only)</summary>

1. Must say: any Azure tenant's service can reach the server's port.
2. Must say: a small hourly fee, plus a little latency on the hop.
3. Must say: public access is off, the name resolves only inside the network, and a connection attempt from outside fails.

</details>

**Done when:** the D12 row is written, the order and the proof are written, and the learner has said which step breaks the apps if it runs too early.

### Phase 12 end: Evidence Ledger and senior questions

**Evidence Ledger prompt.** Ask the learner to report *Ran & Passed* (nothing; this phase creates nothing), *Read statically* (the current 03 firewall lines and DESIGN section 8), and *Untested* (every resource in the design, which is not built).

Four senior interview questions:
1. What is the smallest private change that removes the Azure-services rule?
2. Why a private DNS zone, and what breaks without it?
3. What does a private endpoint cost, and where does it add latency?
4. How would you prove there is no public path to the database?

<details><summary>Answer hints (tutor only)</summary>

1. Put the environment and the server on the same private network, then remove the rule, in that order.
2. The server name stops resolving to the private address inside the network, so the apps cannot connect.
3. A small hourly fee for the endpoint, and one extra network hop.
4. Check the server's public access setting, check the name resolves inside only, and attempt a connection from outside the network, which must fail.

</details>

Critique every answer bluntly after the learner gives it. Name what is missing and what would fail first in production.

## Phase gates (tutor reminders)

- Do not run a script until the previous phase's "done when" passes.
- Script 03 is not idempotent. Re-run it only after teardown, with a purged or new vault name.
- End every session with the teardown stage's command. Charges continue while the resources exist.
- Phases 9 to 11 need the platform up. Phase 10 pauses it, so resume before phases 9 and 11.
- Phase 12 creates nothing. It can be done at any time after phase 6.
