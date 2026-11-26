#!/usr/bin/env bash
# Usage: bash code/deploy/02-resource-group-and-registry.sh
# Job: create the resource group (the cost and cleanup boundary) and the Azure Container Registry for the images.
set -euo pipefail
source "$(dirname "$0")/01-env.sh"
require_set

az account set --subscription "$AZ_SUBSCRIPTION_ID"

# Register the resource providers this project uses. Registration is a no-op when already done.
for provider in Microsoft.App Microsoft.ContainerRegistry Microsoft.DBforPostgreSQL Microsoft.KeyVault Microsoft.OperationalInsights; do
  az provider register --namespace "$provider" --wait --output none
done

az group create --name "$RG_NAME" --location "$AZ_LOCATION" --output none
az acr create --name "$ACR_NAME" --resource-group "$RG_NAME" --location "$AZ_LOCATION" \
  --sku Basic --admin-enabled false --output none

echo "Resource group: $RG_NAME"
echo "Registry login server: $(az acr show --name "$ACR_NAME" --query loginServer -o tsv)"
