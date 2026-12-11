"""Sign-up, log-in, log-out, me, and health endpoints (P1.1, step 5).

Errors use the same JSON shape for every failure: {"detail": "..."}.
"""

import unicodedata
from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, connection, transaction
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.utils import timezone
from ninja import NinjaAPI, Schema
from ninja.errors import HttpError

from accounts import audit
from accounts.auth_sessions import (
    clear_session_cookie,
    create_session,
    revoke_request_session,
    set_session_cookie,
    user_for_request,
)
from accounts.csrf import issue_token, require_csrf
from accounts.demo import start_demo
from accounts.models import LoginFailure, User
from accounts.passwords import hash_password, is_long_enough, verify_password

api = NinjaAPI(version="1", urls_namespace="v1", docs_url=None)

# Used to spend the same time on an unknown email as on a real one.
_DUMMY_HASH = hash_password("timing-equaliser-not-a-real-password")

INVALID_LOGIN = "Invalid email or password"
LOGIN_LIMIT = 10
LOGIN_WINDOW = timedelta(minutes=15)


class Credentials(Schema):
    email: str
    password: str


def _normalise_email(raw: str) -> str:
    # NFKC folds look-alike characters (e.g. long s) so every spelling maps to one
    # value; the counter key and the account lookup then always agree.
    return unicodedata.normalize("NFKC", raw).strip().lower()


def _is_storable_email(email: str) -> bool:
    # Plain ASCII only: Unicode case rules differ between Python and PostgreSQL
    # (e.g. dotless i), which let one mailbox have several rate-limit counters.
    return email.isascii() and len(email) <= 254


def _clean_email(raw: str) -> str:
    email = _normalise_email(raw)
    if not _is_storable_email(email):
        raise HttpError(422, "Enter a valid email address")
    try:
        validate_email(email)
    except ValidationError as exc:
        raise HttpError(422, "Enter a valid email address") from exc
    return email


def _user_json(user: User) -> dict[str, object]:
    return {"id": user.pk, "email": user.email}


@api.get("/auth/csrf", auth=None)
def csrf_token(request: HttpRequest) -> dict[str, str]:
    issue_token(request)
    return {"status": "ok"}


@api.get("/health", auth=None)
def health(request: HttpRequest) -> dict[str, object]:
    return {"status": "ok", "demo": bool(getattr(settings, "PV_DEMO_ENABLED", False))}


@api.post("/auth/signup", auth=None)
def signup(request: HttpRequest, payload: Credentials) -> JsonResponse:
    require_csrf(request)
    email = _clean_email(payload.email)
    if not is_long_enough(payload.password):
        raise HttpError(422, "Password must be at least 12 characters")
    if User.objects.filter(email=email).exists():
        raise HttpError(409, "An account with this email already exists")
    try:
        with transaction.atomic():
            user = User.objects.create(email=email, password_hash=hash_password(payload.password))
            audit.record(request, "signup", "user", str(user.pk), user=user)
    except IntegrityError as exc:
        # Lost a race with a concurrent sign-up for the same email.
        raise HttpError(409, "An account with this email already exists") from exc
    # A new account starts signed in (decision 0002: sign-up creates the session).
    raw_token = create_session(user, request)
    response = JsonResponse(_user_json(user), status=201)
    set_session_cookie(response, raw_token)
    return response


@api.post("/auth/demo", auth=None)
def demo(request: HttpRequest) -> JsonResponse:
    require_csrf(request)
    return start_demo(request)


@api.post("/auth/login", auth=None)
def login(request: HttpRequest, payload: Credentials) -> JsonResponse:
    require_csrf(request)
    email = _normalise_email(payload.email)
    if not _is_storable_email(email):
        # No stored account can match a non-ASCII or over-long address; refuse uniformly.
        raise HttpError(401, INVALID_LOGIN)
    user: User | None = None
    with transaction.atomic():
        # Serialise attempts per email: concurrent guesses queue behind this lock,
        # so each one sees every earlier failure and the limit cannot be overshot.
        with connection.cursor() as cursor:
            cursor.execute("select pg_advisory_xact_lock(hashtext(%s))", [email])
        since = timezone.now() - LOGIN_WINDOW
        if LoginFailure.objects.filter(email=email, failed_at__gte=since).count() >= LOGIN_LIMIT:
            raise HttpError(429, "Too many failed sign-in attempts. Try again later.")
        user = User.objects.filter(email=email, deleted_at__isnull=True).first()
        stored = user.password_hash if user else _DUMMY_HASH
        password_ok = verify_password(stored, payload.password)
        if user is None or not password_ok:
            LoginFailure.objects.create(email=email)
            user = None
    if user is None:
        raise HttpError(401, INVALID_LOGIN)
    raw_token = create_session(user, request)
    audit.record(request, "login", "user", str(user.pk), user=user)
    response = JsonResponse(_user_json(user), status=200)
    set_session_cookie(response, raw_token)
    return response


@api.post("/auth/logout", auth=None)
def logout(request: HttpRequest) -> HttpResponse:
    require_csrf(request)
    current = user_for_request(request)
    revoke_request_session(request)
    if current is not None:
        audit.record(request, "logout", "user", str(current.pk), user=current)
    response = HttpResponse(status=204)
    clear_session_cookie(response)
    return response


@api.get("/auth/me", auth=None)
def me(request: HttpRequest) -> JsonResponse:
    user = user_for_request(request)
    if user is None:
        raise HttpError(401, "Not signed in")
    return JsonResponse(_user_json(user), status=200)
