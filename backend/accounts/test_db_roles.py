import pytest
from django.db import connection


def _privs(table: str, privilege: str) -> bool:
    with connection.cursor() as cursor:
        cursor.execute("select has_table_privilege('pv_app', %s, %s)", [table, privilege])
        return bool(cursor.fetchone()[0])


def _role_exists() -> bool:
    with connection.cursor() as cursor:
        cursor.execute("select 1 from pg_roles where rolname = 'pv_app'")
        return cursor.fetchone() is not None


@pytest.mark.django_db
def test_app_role_has_exactly_the_rights_each_app_table_needs() -> None:
    assert _role_exists(), "pv_app role missing: run scripts/db_roles.sql as the admin first"
    for table in ["accounts_user", "accounts_session"]:
        for privilege in ["SELECT", "INSERT", "UPDATE", "DELETE"]:
            assert _privs(table, privilege), f"pv_app lacks {privilege} on {table}"
    assert _privs("accounts_loginfailure", "SELECT")
    assert _privs("accounts_loginfailure", "INSERT")
    assert not _privs("accounts_loginfailure", "UPDATE")
    assert not _privs("accounts_loginfailure", "DELETE")
    assert _privs("accounts_auditevent", "SELECT")
    assert _privs("accounts_auditevent", "INSERT")
    assert not _privs("accounts_auditevent", "UPDATE")
    assert not _privs("accounts_auditevent", "DELETE")


@pytest.mark.django_db
def test_new_table_gets_app_role_grants_by_default() -> None:
    # Proves ALTER DEFAULT PRIVILEGES works: later tables (forms, jobs) need no hand-written grant.
    assert _role_exists(), "pv_app role missing: run scripts/db_roles.sql as the admin first"
    with connection.cursor() as cursor:
        cursor.execute("create table probe_default_grants (id int)")
    for privilege in ["SELECT", "INSERT", "UPDATE", "DELETE"]:
        assert _privs("probe_default_grants", privilege), privilege


@pytest.mark.django_db
def test_app_role_rights_on_form_tables() -> None:
    assert _role_exists(), "pv_app role missing: run scripts/db_roles.sql as the admin first"
    for table in ["forms_form", "forms_formfield", "forms_job"]:
        for privilege in ["SELECT", "INSERT", "UPDATE", "DELETE"]:
            assert _privs(table, privilege), f"pv_app lacks {privilege} on {table}"
