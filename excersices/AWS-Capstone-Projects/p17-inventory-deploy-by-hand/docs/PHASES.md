# p17: Deploy it yourself, build phases

Course build text: "The inventory agent running on a container host, then deleted cleanly." Phase numbers match the script numbers for phases 1 to 7, so "phase 5" means `05-build-and-push.sh`. Phase 8 runs `99-teardown.sh`. Phase 0 is not scripted, so nine phases use eight scripts. Review pass: the phase names below now carry their file names. Every phase has a "done when" check you run yourself. None of this has been run.

| Phase | Build | Done when (testable) | Concepts | Time |
|---|---|---|---|---|
| 0. Prerequisites (not scripted) | Azure CLI installed. `az login`. Subscription chosen. Docker running. A budget alert created in Cost Management | `az account show --query name -o tsv` prints your subscription. `docker info` works. The budget appears in Cost Management | Budgets before billable resources. Least privilege for your own account | 30 min |
| 1. Names (01-env.sh) | Edit every `REPLACE-ME` value. Export `AZURE_API_KEY`, `AZURE_HAIKU_ENDPOINT`, `AZURE_HAIKU_MODEL_NAME` in your shell | `bash -c 'source code/deploy/01-env.sh && require_set && echo ok'` prints `ok`. With a placeholder left, it prints the name and exits 1 | Environment variables, placeholders, fail fast, why secrets are not in names | 30 min |
| 2. Resource group and registry (02-resource-group-and-registry.sh) | Register providers. Create the resource group and the Basic registry with the admin user off | `az acr show --name $ACR_NAME --query provisioningState -o tsv` prints `Succeeded` | Resource groups as the cost and cleanup boundary. Registry admin user versus managed identity | 15 min |
| 3. Key Vault and PostgreSQL (03-postgres.sh) | Key Vault with RBAC. Four secrets. PostgreSQL server (B1ms), firewall rules, database, `database-url` secret | `az keyvault secret list --vault-name $KV_NAME --query "[].name" -o tsv` shows the four names. `az postgres flexible-server show --resource-group $RG_NAME --name $PG_SERVER --query state -o tsv` prints `Ready` | Secrets in Key Vault, RBAC roles, TLS, firewall rules, connection URL format | 30 min (server creation is most of it) |
| 4. Container Apps environment (04-container-apps-env.sh) | Log Analytics workspace (30-day retention). Container Apps environment connected to it | `az containerapp env show --name $ACA_ENV --resource-group $RG_NAME --query properties.provisioningState -o tsv` prints `Succeeded` | Managed platform. Logs as a product. Consumption environment | 15 min |
| 5. Build and push (05-build-and-push.sh) | Build `inventory-api` and `inventory-web` from p15's `code/` with `linux/amd64`. Push both | `az acr repository list --name $ACR_NAME -o tsv` lists both names. `docker image inspect` on the api image shows `linux/amd64` | Image build context, non-root users, `.dockerignore` keeps `.env` out | 30 min |
| 6. Deploy the apps (06-deploy-apps.sh) | One managed identity with `AcrPull` and `Key Vault Secrets User`. `api` on port 8000. `web` on port 7860 | `curl -s https://<API_FQDN>/health` returns `{"status":"ok"}`. Opening the web URL shows the chat box. A stock question gets a reply that names the tool used. The database is empty until you load the seed by hand (DESIGN section 12, item 6), so the reply may say "not found" | Managed identity, Key Vault references, ingress, scale to zero, secret versus env | 30 min |
| 7. Restart test (07-restart-test.sh) | Wake the API, write a marker row, restart the revision, read the row back | The script prints `PASS: restart-... survived the restart.` | Data in PostgreSQL, not in the container. Revision restart | 20 min |
| 8. Teardown (99-teardown.sh) | Type the resource group name. Delete it | `az group exists --name $RG_NAME` prints `false`. The Cost Management view shows no new daily spend | Cleanup as part of the deploy, soft delete on Key Vault | 15 min |

**Total:** about 3 hours, of which most is waiting for Azure.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `ERROR: X is still a placeholder` | A `REPLACE-ME` value was not edited in `01-env.sh` | Edit that line, then re-run |
| `AZURE_API_KEY: export AZURE_API_KEY in your shell` | The variable is not exported in this terminal | `export AZURE_API_KEY=...` in the same shell, then re-run 03 or 06 |
| Registry or Key Vault "name is not available" | Names are global across Azure | Pick another name in `01-env.sh` |
| Key Vault "Forbidden" on secret set, or script 03 retries and fails | The secrets officer role has not applied yet | Wait two minutes and re-run 03 from the start (or delete the resource group and re-run from 02) |
| Server create fails: region, SKU or version not available | Burstable tier or the version is not offered in that region | Choose another `AZ_LOCATION`, or check the offer with `az postgres flexible-server list-skus --location <region>` and change `PG_VERSION` |
| `exec format error` in the container logs | Image built for Apple Silicon (arm64) | Script 05 already uses `--platform linux/amd64`. Re-run 05, then 06 |
| `denied: requested access to the resource is denied` on pull | The identity lacks `AcrPull`, or it has not applied yet | Check the role assignment on the registry. Wait a minute, then re-run 06 |
| Revision fails with a Key Vault reference error | `Key Vault Secrets User` not applied, or wrong identity on the secret | Wait, then re-run 06. Confirm the identity ID matches `identityref` |
| Chat shows HTTP 401 | The web and api do not hold the same `inventory-api-key` value | Both must reference secret `inventory-api-key`. Re-run 06 |
| Chat shows HTTP 500 | Bad database URL, or the model endpoint or key is wrong | Read the logs: `az containerapp logs show --name $API_APP --resource-group $RG_NAME --follow` |
| `FAIL: marker row not visible before the restart` | Your IP is not in the firewall (it changed) | Add a rule: `az postgres flexible-server firewall-rule create --resource-group $RG_NAME --name $PG_SERVER --rule-name my-ip-2 --start-ip-address <ip> --end-ip-address <ip>` |
| `relation "products" does not exist` | The API has not started, so startup has not created the tables | Run script 07 again (it wakes the API first), or check the API logs |
| `az postgres flexible-server execute` not recognised | The `rdbms-connect` extension is missing | Script 07 installs it. Or run `az extension add --name rdbms-connect --yes` |
| First request after idle takes 20 to 40 s | Scale to zero cold start | Expected. Retry. Measured in script 07 |
| Teardown reports the Key Vault name is still reserved | Soft delete keeps the name for 90 days | Purge only if you need the name back: `az keyvault purge --name $KV_NAME` |
| `az group exists` still prints `true` a minute later | Deletion runs in the background | Wait, then check again. Resource group deletion can take several minutes |

## Phase gates

- Do not run a script until the previous phase's "done when" check passes.
- Script 03 is not idempotent. Re-run it only after 99, or with new names.
- Run 99 when you finish. Charges continue while the resources exist.
