#!/usr/bin/env bash
# Usage: bash code/deploy/07-restart-test.sh
# Job: prove the data lives in PostgreSQL, not in the container. Five checks, each one prints its result:
#   0. the api has no public address, one replica starts, the active revision is Healthy AND Running, and the tables exist,
#   1. write a marker row (and a product row), 2. record the replica names, restart the revision,
#   3. check the replica names CHANGED (a new replica really started), then Healthy and Running again,
#   4. read back the marker row, and check it appears exactly once and the product row still exists.
#   Prints PASS or FAIL. Exits 1 on FAIL.
# The API has internal ingress, so this script checks revision and replica state, not /health from your laptop.
# The password never goes on the command line: psql reads it from the PGPASSWORD variable.
# It uses the ADMIN login on purpose: the inventory_app role cannot write stock_movements (p15 scripts/least_privilege.sql).
# Open item (DESIGN section 12, item 5): this script is an admin-only check.
# Flags used here are not all verified on the day. Check them with `az containerapp replica list --help`
# and `az containerapp revision restart --help` (see the list in code/README.md).
set -euo pipefail
source "$(dirname "$0")/01-env.sh"
require_set

command -v psql >/dev/null 2>&1 || {
  echo "ERROR: psql is not installed. On macOS: brew install libpq, then brew link --force libpq." >&2
  exit 1
}
az extension add --name containerapp --upgrade --yes --output none

PG_FQDN="$(az postgres flexible-server show --resource-group "$RG_NAME" --name "$PG_SERVER" \
  --query fullyQualifiedDomainName -o tsv)"
PG_PASSWORD="$(az keyvault secret show --vault-name "$KV_NAME" --name pg-admin-password --query value -o tsv)"
TOKEN="restart-$(date -u +%Y%m%dT%H%M%SZ)"

# Check 0a: the api must stay private. A public api would make this test meaningless for the design.
EXTERNAL="$(az containerapp show --name "$API_APP" --resource-group "$RG_NAME" \
  --query properties.configuration.ingress.external -o tsv)"
if [[ "$EXTERNAL" != "false" ]]; then
  echo "FAIL: $API_APP has external ingress. Make it internal first (stage 6.2, the fix step)." >&2
  exit 1
fi

# Scale to zero means no API replica runs until a request arrives. Keep one replica during this test.
# The trap puts min-replicas back to 0 when the script ends, even after FAIL.
trap 'az containerapp update --name "$API_APP" --resource-group "$RG_NAME" --min-replicas 0 --output none || true' EXIT
az containerapp update --name "$API_APP" --resource-group "$RG_NAME" --min-replicas 1 --output none

run_sql() {  # usage: OUTPUT="$(run_sql "SQL")". Plain output with no headers, so grep can search it.
  PGPASSWORD="$PG_PASSWORD" PGSSLMODE=require psql \
    "host=$PG_FQDN port=5432 dbname=$PG_DB user=$PG_ADMIN" \
    --no-psqlrc --quiet --tuples-only --no-align --command "$1"
}

active_revision() {
  az containerapp revision list --name "$API_APP" --resource-group "$RG_NAME" \
    --query "[?properties.active].name | [0]" -o tsv
}

replica_names() {  # usage: replica_names REVISION. Sorted names, one per line. Empty when no replica runs.
  az containerapp replica list --name "$API_APP" --resource-group "$RG_NAME" --revision "$1" \
    --query "[].name" -o tsv | sort
}

wait_for_api() {  # passes when the active revision is Healthy and Running (both fields, not one)
  local attempt health running
  for attempt in $(seq 1 12); do
    health="$(az containerapp revision list --name "$API_APP" --resource-group "$RG_NAME" \
      --query "[?properties.active].properties.healthState | [0]" -o tsv)"
    running="$(az containerapp revision list --name "$API_APP" --resource-group "$RG_NAME" \
      --query "[?properties.active].properties.runningState | [0]" -o tsv)"
    if [[ "$health" == "Healthy" && "$running" == "Running" ]]; then
      return 0
    fi
    echo "API revision not ready yet (attempt $attempt of 12, health: ${health:-none}, running: ${running:-none}). Waiting 10 s."
    sleep 10
  done
  echo "FAIL: the API revision was not Healthy and Running within two minutes." >&2
  exit 1
}

echo "0. Checking the API is Healthy and Running. The tables come from the seed (stage 9.1), not from the API"
wait_for_api
TABLES="$(run_sql "SELECT count(*) FROM information_schema.tables WHERE table_name IN ('products', 'stock_movements')")"
if [[ "$TABLES" != "2" ]]; then
  echo "FAIL: the tables are missing (found $TABLES of 2). Run the seed (stage 9.1) first, then this script." >&2
  exit 1
fi

echo "1. Writing marker row $TOKEN"
run_sql "INSERT INTO products (sku, name, supplier, unit_cost, reorder_point, order_quantity)
         VALUES ('RST-001', 'Restart test marker (fictional)', 'Fictional Test Supplier', 0.01, 0, 1)
         ON CONFLICT (sku) DO NOTHING" >/dev/null
run_sql "INSERT INTO stock_movements (sku, qty_change, reason) VALUES ('RST-001', 1, '$TOKEN')" >/dev/null

BEFORE="$(run_sql "SELECT reason FROM stock_movements WHERE reason = '$TOKEN'")"
if [[ "$BEFORE" != *"$TOKEN"* ]]; then
  echo "FAIL: marker row not visible before the restart. Check the firewall rule for MY_PUBLIC_IP." >&2
  exit 1
fi

echo "2. Recording the running replicas, then restarting the active API revision"
REVISION="$(active_revision)"
BEFORE_REPLICAS="$(replica_names "$REVISION")"
if [[ -z "$BEFORE_REPLICAS" ]]; then
  echo "FAIL: no replica is running on $REVISION before the restart." >&2
  exit 1
fi
az containerapp revision restart --name "$API_APP" --resource-group "$RG_NAME" --revision "$REVISION" --output none

echo "3. Waiting for the API after the restart, then checking that new replicas started"
sleep 20   # give the old replica time to stop, so the check below sees the new one
wait_for_api
AFTER_REPLICAS="$(replica_names "$(active_revision)")"
if [[ -n "$AFTER_REPLICAS" && "$AFTER_REPLICAS" == "$BEFORE_REPLICAS" ]]; then
  echo "FAIL: the replica names did not change, so no new replica started. The restart did not happen." >&2
  exit 1
fi

echo "4. Reading the marker row back from PostgreSQL, exactly once, and the product row"
AFTER="$(run_sql "SELECT reason FROM stock_movements WHERE reason = '$TOKEN'")"
COUNT="$(run_sql "SELECT count(*) FROM stock_movements WHERE reason = '$TOKEN'")"
PRODUCT="$(run_sql "SELECT count(*) FROM products WHERE sku = 'RST-001'")"
if [[ "$AFTER" != *"$TOKEN"* ]]; then
  echo "FAIL: $TOKEN is gone after the restart." >&2
  exit 1
fi
if [[ "$COUNT" != "1" || "$PRODUCT" != "1" ]]; then
  echo "FAIL: expected one movement and one product row, found $COUNT movement(s) and $PRODUCT product row(s)." >&2
  exit 1
fi
echo "PASS: $TOKEN survived the restart. Replicas changed, the revision was Healthy and Running, and the row was read back once."
