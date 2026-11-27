#!/usr/bin/env bash
# Usage: edit the REPLACE-ME values below. Scripts 02 to 99 source this file. Do not run it on its own.
# Job: names and placeholder values for every step. Names only: no secret values live in this file.
# Secrets are created in Key Vault by 03, from values you export in your shell.
set -euo pipefail

export AZ_SUBSCRIPTION_ID="REPLACE-ME-subscription-guid"
export AZ_LOCATION="REPLACE-ME-region-name"          # a region where you have quota for PostgreSQL and Container Apps
export RG_NAME="REPLACE-ME-resource-group-name"
export ACR_NAME="REPLACE-ME-registry-name"           # 5 to 50 letters and digits, globally unique
export KV_NAME="REPLACE-ME-key-vault-name"           # 3 to 24 letters, digits and hyphens, globally unique
export PG_SERVER="REPLACE-ME-postgres-server-name"   # globally unique
export PG_ADMIN="REPLACE-ME-pg-admin-user"           # not "admin" or "postgres"
export PG_DB="inventory"
export PG_VERSION="16"                               # check the versions your region offers on the day
export MY_PUBLIC_IP="REPLACE-ME-your-ipv4-address"   # allowed through the database firewall for scripts 03 and 07
export LA_NAME="REPLACE-ME-log-analytics-name"
export ACA_ENV="REPLACE-ME-container-apps-env-name"
export IDENTITY_NAME="REPLACE-ME-identity-name"
export API_APP="REPLACE-ME-api-app-name"
export WEB_APP="REPLACE-ME-web-app-name"
export IMAGE_TAG="REPLACE-ME-image-tag"              # for example v1

# Paths are computed from this file's location, so the scripts work from any folder.
DEPLOY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export DOCKER_DIR="$DEPLOY_DIR/docker"

# APP_CODE_DIR is p15's code/ folder: the build context for script 05.
# To use another copy, export APP_CODE_DIR in your shell before you run the scripts.
# Otherwise the first match wins: p15 beside this project (your Capstone-Practice copy), then the reference copy.
if [[ -z "${APP_CODE_DIR:-}" ]]; then
  for candidate in "$DEPLOY_DIR/../../../p15-inventory-start-here/code" \
                   "$DEPLOY_DIR/../../../../AWS-Capstone-Projects/p15-inventory-start-here/code"; do
    if [[ -d "$candidate" ]]; then
      APP_CODE_DIR="$candidate"
      break
    fi
  done
fi
if [[ -n "${APP_CODE_DIR:-}" && -d "$APP_CODE_DIR" ]]; then
  APP_CODE_DIR="$(cd "$APP_CODE_DIR" && pwd)"
fi
export APP_CODE_DIR="${APP_CODE_DIR:-}"   # empty when no p15 folder was found; script 05 stops with a message

require_set() {
  local name value bad=0
  for name in AZ_SUBSCRIPTION_ID AZ_LOCATION RG_NAME ACR_NAME KV_NAME PG_SERVER PG_ADMIN \
              MY_PUBLIC_IP LA_NAME ACA_ENV IDENTITY_NAME API_APP WEB_APP IMAGE_TAG; do
    value="${!name}"
    if [[ -z "$value" || "$value" == REPLACE-ME* ]]; then
      echo "ERROR: $name is still a placeholder. Set it in code/deploy/01-env.sh." >&2
      bad=1
    fi
  done
  if [[ $bad -ne 0 ]]; then
    exit 1
  fi
}
