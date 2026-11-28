#!/usr/bin/env bash
# One-command teardown. Deletes the resource group, so every resource in it goes too (registry, environment, app).
# Key Vault is soft-deleted by Azure for its retention period; purge it separately if the name must be reused.
# Usage: RESOURCE_GROUP=<name> bash deploy/teardown.sh
# NOT RUN in this repo: a live step, after the learner has deployed and checked the URL.
set -euo pipefail

: "${RESOURCE_GROUP:?set RESOURCE_GROUP to the group that holds the Container App}"

echo "This deletes resource group $RESOURCE_GROUP and every resource in it. It cannot be undone."
az group show --name "$RESOURCE_GROUP" --query name --output tsv > /dev/null
az group delete --name "$RESOURCE_GROUP" --yes --no-wait
echo "Delete started. Check it finished with: az group exists --name $RESOURCE_GROUP"
