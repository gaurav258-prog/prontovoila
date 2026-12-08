-- One-time setup by the database administrator, before migrations.
-- Creates the application role. Run once per cluster as a superuser:
--   psql -h <host> -p <port> -U <admin> -d postgres -f scripts/db_roles.sql
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'pv_app') THEN
        CREATE ROLE pv_app NOLOGIN;
    END IF;
END
$$;

GRANT pv_app TO prontovoila;
