-- Least-privilege roles for the inventory app (DESIGN section 8; open question 8, closed in the 27 Nov pass).
-- Run once, as the admin login, after the seed has created the tables:
--   psql "$DATABASE_ADMIN_URL" -v app_password="$APP_PASSWORD" -v retention_password="$RETENTION_PASSWORD" \
--        -f scripts/least_privilege.sql
-- Passwords come from your shell or Key Vault. They never go in this file. :'name' quotes a value as a literal.
-- The API connects as inventory_app (DATABASE_URL). The retention job connects as inventory_retention (RETENTION_DATABASE_URL).

CREATE ROLE inventory_app LOGIN PASSWORD :'app_password';
CREATE ROLE inventory_retention LOGIN PASSWORD :'retention_password';

REVOKE CREATE ON SCHEMA public FROM PUBLIC;
SELECT format('GRANT CONNECT ON DATABASE %I TO inventory_app, inventory_retention', current_database()) \gexec
GRANT USAGE ON SCHEMA public TO inventory_app, inventory_retention;

-- The API: read stock and products, upsert product reference data, append to the chat log.
-- It cannot write stock_movements (no INSERT, UPDATE or DELETE there), cannot read chat_log, and cannot DROP or CREATE.
GRANT SELECT, INSERT, UPDATE ON products TO inventory_app;
GRANT SELECT ON stock_movements TO inventory_app;
GRANT INSERT ON chat_log TO inventory_app;
GRANT USAGE ON SEQUENCE chat_log_id_seq TO inventory_app;

-- The retention job: delete old chat rows, nothing else.
GRANT SELECT, DELETE ON chat_log TO inventory_retention;

-- Check: psql "$DATABASE_ADMIN_URL" -c '\du inventory_*'  and  \dp products  (then connect as inventory_app and try
-- INSERT INTO stock_movements: it must fail with "permission denied").
