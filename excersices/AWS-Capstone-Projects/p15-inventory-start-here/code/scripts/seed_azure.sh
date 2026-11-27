#!/usr/bin/env bash
# Seed the Azure PostgreSQL database with the three fictional SKUs (DESIGN open question 9, closed in the 27 Nov pass).
# Creates the tables too, so it needs the ADMIN login, not inventory_app. Run it from code/ after the least-privilege script.
#   SEED_DATABASE_URL='postgresql+psycopg://ADMIN:...@HOST:5432/inventory?sslmode=require' bash scripts/seed_azure.sh
# The URL stays in your shell environment. Never write it into a file or paste it into chat.
set -euo pipefail

: "${SEED_DATABASE_URL:?set SEED_DATABASE_URL to the admin URL with sslmode=require (the value is not printed)}"

cd "$(dirname "$0")/.."
python -m app.db.seed
