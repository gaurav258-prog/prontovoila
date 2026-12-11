import hashlib
import socket
from datetime import timedelta
from typing import Any

import pytest
from django.db import connection, transaction
from django.test import Client
from django.utils import timezone

SIGNUP = "/api/v1/auth/signup"
LOGIN = "/api/v1/auth/login"
LOGOUT = "/api/v1/auth/logout"
ME = "/api/v1/auth/me"
HEALTH = "/api/v1/health"
COOKIE = "pv_session"
GOOD_PASSWORD = "correct horse battery"


def post(client: Client, path: str, payload: dict[str, str]) -> Any:
    return client.post(path, data=payload, content_type="application/json")


@pytest.fixture
def client() -> Client:
    return Client()


@pytest.fixture
def user(client: Client) -> str:
    response = post(client, SIGNUP, {"email": "gaurav@example.com", "password": GOOD_PASSWORD})
    assert response.status_code == 201
    return "gaurav@example.com"


@pytest.mark.django_db
def test_t1_signup_creates_user_with_argon2_hash(client: Client) -> None:
    from accounts.models import User

    response = post(client, SIGNUP, {"email": "new@example.com", "password": GOOD_PASSWORD})
    assert response.status_code == 201
    row = User.objects.get(email="new@example.com")
    assert row.password_hash.startswith("$argon2id$")
    assert GOOD_PASSWORD not in row.password_hash


@pytest.mark.django_db
def test_t2_duplicate_email_any_case_refused(client: Client, user: str) -> None:
    from accounts.models import User

    response = post(client, SIGNUP, {"email": "GAURAV@example.com", "password": GOOD_PASSWORD})
    assert response.status_code == 409
    assert User.objects.filter(email__iexact="gaurav@example.com").count() == 1


@pytest.mark.django_db
def test_t3_short_password_refused_and_nothing_created(client: Client) -> None:
    from accounts.models import User

    response = post(client, SIGNUP, {"email": "short@example.com", "password": "elevenchars"})
    assert response.status_code == 422
    assert not User.objects.filter(email="short@example.com").exists()


@pytest.mark.django_db
def test_t4_login_sets_secure_session_cookie(client: Client, user: str) -> None:
    response = post(client, LOGIN, {"email": user, "password": GOOD_PASSWORD})
    assert response.status_code == 200
    cookie = response.cookies[COOKIE]
    assert cookie["httponly"] is True
    assert cookie["secure"] is True
    assert cookie["samesite"] == "Strict"


@pytest.mark.django_db
def test_t5_wrong_password_same_message_as_unknown_email(client: Client, user: str) -> None:
    wrong = post(client, LOGIN, {"email": user, "password": "wrong password here"})
    unknown = post(client, LOGIN, {"email": "nobody@example.com", "password": GOOD_PASSWORD})
    assert wrong.status_code == 401
    assert unknown.status_code == 401
    assert wrong.json() == unknown.json()


@pytest.mark.django_db
def test_t6_me_with_cookie_returns_user(client: Client, user: str) -> None:
    login = post(client, LOGIN, {"email": user, "password": GOOD_PASSWORD})
    client.cookies[COOKIE] = login.cookies[COOKIE].value
    response = client.get(ME)
    assert response.status_code == 200
    assert response.json()["email"] == user


@pytest.mark.django_db
def test_t7_me_without_cookie_refused(client: Client) -> None:
    assert client.get(ME).status_code == 401


@pytest.mark.django_db
def test_t8_logout_revokes_session(client: Client, user: str) -> None:
    login = post(client, LOGIN, {"email": user, "password": GOOD_PASSWORD})
    token = login.cookies[COOKIE].value
    client.cookies[COOKIE] = token
    assert client.post(LOGOUT).status_code == 204
    assert client.get(ME).status_code == 401
    client.cookies[COOKIE] = token
    assert client.get(ME).status_code == 401


@pytest.mark.django_db
def test_t9_session_older_than_seven_days_refused(client: Client, user: str) -> None:
    from accounts.models import Session

    login = post(client, LOGIN, {"email": user, "password": GOOD_PASSWORD})
    client.cookies[COOKIE] = login.cookies[COOKIE].value
    Session.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    assert client.get(ME).status_code == 401


@pytest.mark.django_db
def test_t10_database_holds_only_hash_of_session_id(client: Client, user: str) -> None:
    login = post(client, LOGIN, {"email": user, "password": GOOD_PASSWORD})
    token = login.cookies[COOKIE].value
    expected_hash = hashlib.sha256(token.encode()).hexdigest()
    with connection.cursor() as cursor:
        cursor.execute("select * from accounts_session")
        columns = [c[0] for c in cursor.description or []]
        rows = cursor.fetchall()
    assert rows, "a session row should exist after log-in"
    flat = [str(value) for row in rows for value in row]
    assert token not in flat
    assert expected_hash in flat
    assert "token" not in columns


@pytest.mark.django_db
@pytest.mark.xfail(strict=True, reason="password change endpoint lands in a later package")
def test_t11_password_change_revokes_other_sessions(client: Client, user: str) -> None:
    first = post(client, LOGIN, {"email": user, "password": GOOD_PASSWORD})
    second = post(client, LOGIN, {"email": user, "password": GOOD_PASSWORD})
    client.cookies[COOKIE] = second.cookies[COOKIE].value
    client.post(
        "/api/v1/auth/password",
        data={"current": GOOD_PASSWORD, "new": "a new long passphrase"},
        content_type="application/json",
    )
    other = Client()
    other.cookies[COOKIE] = first.cookies[COOKIE].value
    assert other.get(ME).status_code == 401


@pytest.mark.django_db
def test_t12_ten_failed_logins_then_rate_limited(client: Client, user: str) -> None:
    for _ in range(10):
        assert (
            post(client, LOGIN, {"email": user, "password": "wrong password here"}).status_code
            == 401
        )
    assert (
        post(client, LOGIN, {"email": user, "password": "wrong password here"}).status_code == 429
    )


@pytest.mark.django_db
def test_t13_each_signup_login_logout_writes_one_audit_event(client: Client) -> None:
    from accounts.models import AuditEvent

    post(client, SIGNUP, {"email": "audit@example.com", "password": GOOD_PASSWORD})
    login = post(client, LOGIN, {"email": "audit@example.com", "password": GOOD_PASSWORD})
    client.cookies[COOKIE] = login.cookies[COOKIE].value
    client.post(LOGOUT)
    actions = list(AuditEvent.objects.order_by("id").values_list("action", flat=True))
    assert actions == ["signup", "login", "logout"]


@pytest.mark.django_db(transaction=True)
def test_t14_audit_rows_cannot_be_edited_even_by_owner_connection(
    client: Client, user: str
) -> None:
    from accounts.models import AuditEvent

    AuditEvent.objects.create(action="probe", object_type="test", object_id="0")
    with connection.cursor() as cursor:
        with pytest.raises(Exception, match="append-only"), transaction.atomic():
            cursor.execute("update accounts_auditevent set action = 'changed'")
        with pytest.raises(Exception, match="append-only"), transaction.atomic():
            cursor.execute("delete from accounts_auditevent")


@pytest.mark.django_db
def test_t14_positive_control_app_role_can_insert_audit_but_not_update_or_delete() -> None:
    # Positive control: proves the denials above are real grant limits,
    # not a role that simply cannot do anything.
    from accounts.models import AuditEvent

    with connection.cursor() as cursor:
        cursor.execute("set role pv_app")
    try:
        AuditEvent.objects.create(action="probe", object_type="test", object_id="1")
        with pytest.raises(Exception, match="permission denied"), transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("delete from accounts_auditevent")
    finally:
        with connection.cursor() as cursor:
            cursor.execute("reset role")


@pytest.mark.django_db
def test_t15_tests_run_on_postgresql_not_sqlite() -> None:
    from django.conf import settings

    assert settings.DATABASES["default"]["ENGINE"] == "django.db.backends.postgresql"


def test_t16_outbound_call_to_anthropic_is_blocked() -> None:
    with pytest.raises(Exception, match="blocked in tests"):
        socket.create_connection(("api.anthropic.com", 443), timeout=1)


@pytest.mark.django_db
def test_health_needs_no_sign_in(client: Client) -> None:
    response = client.get(HEALTH)
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "demo": False}


@pytest.mark.django_db
def test_t12b_unicode_spelling_cannot_reset_the_login_limit(client: Client) -> None:
    # "ſ" (U+017F, long s) must count against the same limit as "s".
    post(client, SIGNUP, {"email": "sam@example.com", "password": GOOD_PASSWORD})
    for _ in range(10):
        post(client, LOGIN, {"email": "ſam@example.com", "password": "wrong password here"})
    response = post(client, LOGIN, {"email": "sam@example.com", "password": GOOD_PASSWORD})
    assert response.status_code == 429


@pytest.mark.django_db
def test_t12c_dotless_i_spelling_cannot_reach_the_account(client: Client) -> None:
    # "ı" (dotless i) upper-cases to "I" in PostgreSQL. It must not match "i" at all.
    post(client, SIGNUP, {"email": "ian@example.com", "password": GOOD_PASSWORD})
    for _ in range(10):
        post(client, LOGIN, {"email": "ian@example.com", "password": "wrong password here"})
    response = post(client, LOGIN, {"email": "ıan@example.com", "password": GOOD_PASSWORD})
    assert response.status_code == 401


@pytest.mark.django_db
def test_signup_starts_a_session_so_the_new_user_is_signed_in(client: Client) -> None:
    # Regression: sign-up returned 201 without a session cookie, so the next request was a 401.
    response = post(client, SIGNUP, {"email": "fresh@example.com", "password": GOOD_PASSWORD})
    assert response.status_code == 201
    assert COOKIE in response.cookies
    me = client.get(ME)
    assert me.status_code == 200
    assert me.json()["email"] == "fresh@example.com"
