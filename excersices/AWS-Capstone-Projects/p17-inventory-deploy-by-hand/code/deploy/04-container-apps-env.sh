#!/usr/bin/env bash
# Usage: bash code/deploy/04-container-apps-env.sh
# Job: create the Log Analytics workspace (container logs) and the Container Apps environment that runs the apps.
set -euo pipefail
source "$(dirname "$0")/01-env.sh"
require_set

az extension add --name containerapp --upgrade --yes --output none

az monitor log-analytics workspace create --resource-group "$RG_NAME" --workspace-name "$LA_NAME" \
  --location "$AZ_LOCATION" --retention-time 30 --output none
LA_CUSTOMER_ID="$(az monitor log-analytics workspace show --resource-group "$RG_NAME" \
  --workspace-name "$LA_NAME" --query customerId -o tsv)"
LA_SHARED_KEY="$(az monitor log-analytics workspace get-shared-keys --resource-group "$RG_NAME" \
  --workspace-name "$LA_NAME" --query primarySharedKey -o tsv)"

az containerapp env create --name "$ACA_ENV" --resource-group "$RG_NAME" --location "$AZ_LOCATION" \
  --logs-workspace-id "$LA_CUSTOMER_ID" --logs-workspace-key "$LA_SHARED_KEY" --output none
unset LA_SHARED_KEY

echo "Container Apps environment $ACA_ENV is ready. Container logs go to Log Analytics workspace $LA_NAME."
