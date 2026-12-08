from django.db import migrations

GRANT_IF_ROLE_EXISTS = """
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'pv_app') THEN
        GRANT SELECT, INSERT ON accounts_loginfailure TO pv_app;
        GRANT USAGE, SELECT ON SEQUENCE accounts_loginfailure_id_seq TO pv_app;
    ELSE
        RAISE EXCEPTION 'pv_app role missing: run scripts/db_roles.sql as the admin first';
    END IF;
END
$$;
"""

REVOKE_IF_ROLE_EXISTS = """
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'pv_app') THEN
        REVOKE ALL ON accounts_loginfailure FROM pv_app;
    END IF;
END
$$;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0003_login_failure"),
    ]

    operations = [
        migrations.RunSQL(sql=GRANT_IF_ROLE_EXISTS, reverse_sql=REVOKE_IF_ROLE_EXISTS),
    ]
