from django.db import migrations

GRANT_DEFAULTS_IF_ROLE_EXISTS = """
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'pv_app') THEN
        ALTER DEFAULT PRIVILEGES IN SCHEMA public
            GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO pv_app;
        ALTER DEFAULT PRIVILEGES IN SCHEMA public
            GRANT USAGE, SELECT ON SEQUENCES TO pv_app;
    ELSE
        RAISE EXCEPTION 'pv_app role missing: run scripts/db_roles.sql as the admin first';
    END IF;
END
$$;
"""

REVOKE_DEFAULTS_IF_ROLE_EXISTS = """
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'pv_app') THEN
        ALTER DEFAULT PRIVILEGES IN SCHEMA public
            REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES FROM pv_app;
        ALTER DEFAULT PRIVILEGES IN SCHEMA public
            REVOKE USAGE, SELECT ON SEQUENCES FROM pv_app;
    END IF;
END
$$;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0005_audit_append_only_trigger"),
    ]

    operations = [
        migrations.RunSQL(
            sql=GRANT_DEFAULTS_IF_ROLE_EXISTS,
            reverse_sql=REVOKE_DEFAULTS_IF_ROLE_EXISTS,
        ),
    ]
