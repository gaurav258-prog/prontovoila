from django.db import migrations

GRANT_IF_ROLE_EXISTS = """
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'pv_app') THEN
        GRANT USAGE ON SCHEMA public TO pv_app;
        GRANT SELECT, INSERT, UPDATE, DELETE ON accounts_user, accounts_session TO pv_app;
        GRANT SELECT, INSERT ON accounts_auditevent TO pv_app;
        GRANT USAGE, SELECT ON SEQUENCE accounts_user_id_seq,
            accounts_session_id_seq, accounts_auditevent_id_seq TO pv_app;
        REVOKE UPDATE, DELETE ON accounts_auditevent FROM pv_app;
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
        REVOKE ALL ON accounts_user, accounts_session, accounts_auditevent FROM pv_app;
    END IF;
END
$$;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=GRANT_IF_ROLE_EXISTS, reverse_sql=REVOKE_IF_ROLE_EXISTS),
    ]
