#!/usr/bin/env bash
# Usage: bash code/deploy/09-least-privilege.sh     (once, after the seed in stage 9.1 has created the tables)
# Job: create the inventory_app login (the api) and inventory_retention (the retention job) with p15's grants.
#   The SQL is p15's scripts/least_privilege.sql, read from APP_CODE_DIR. It is not copied into this project.
# Passwords come from Key Vault (written by script 03). They reach psql on stdin as \set lines, never on the command line.
# NOT idempotent: a second run fails with "role already exists". Drop the two roles by hand before you re-run.
set -euo pipefail
source "$(dirname "$0")/01-env.sh"
require_set

command -v psql >/dev/null 2>&1 || {
  echo "ERROR: psql is not installed. On macOS: brew install libpq, then brew link --force libpq." >&2
  exit 1
}

SQL_FILE="${APP_CODE_DIR:-}/scripts/least_privilege.sql"
if [[ ! -f "$SQL_FILE" ]]; then
  echo "ERROR: $SQL_FILE not found. Set APP_CODE_DIR in 01-env.sh to p15's code/ folder." >&2
  exit 1
fi

PG_FQDN="$(az postgres flexible-server show --resource-group "$RG_NAME" --name "$PG_SERVER" \
  --query fullyQualifiedDomainName -o tsv)"
PG_PASSWORD="$(az keyvault secret show --vault-name "$KV_NAME" --name pg-admin-password --query value -o tsv)"
APP_PASSWORD="$(az keyvault secret show --vault-name "$KV_NAME" --name inventory-app-db-password --query value -o tsv)"
RETENTION_PASSWORD="$(az keyvault secret show --vault-name "$KV_NAME" --name inventory-retention-db-password --query value -o tsv)"
PSQL_TARGET="host=$PG_FQDN port=5432 dbname=$PG_DB user=$PG_ADMIN"

# The grants name three tables. Stop with a message if the seed has not created them yet.
TABLES="$(PGPASSWORD="$PG_PASSWORD" PGSSLMODE=require psql "$PSQL_TARGET" --no-psqlrc --quiet \
  --tuples-only --no-align --command "SELECT count(*) FROM information_schema.tables WHERE table_name IN ('products', 'stock_movements', 'chat_log')")"
if [[ "$TABLES" != "3" ]]; then
  echo "FAIL: found $TABLES of 3 tables. Run the seed (stage 9.1) first, then this script." >&2
  exit 1
fi

# The passwords go to psql on stdin, before the SQL file. Hex passwords need no quoting.
{
  printf "\\set app_password '%s'\n" "$APP_PASSWORD"
  printf "\\set retention_password '%s'\n" "$RETENTION_PASSWORD"
  cat "$SQL_FILE"
} | PGPASSWORD="$PG_PASSWORD" PGSSLMODE=require psql "$PSQL_TARGET" --no-psqlrc --quiet --set ON_ERROR_STOP=1

unset PG_PASSWORD APP_PASSWORD RETENTION_PASSWORD
echo "Roles created: inventory_app (the api) and inventory_retention (the retention job). Check them in stage 9.1b."
