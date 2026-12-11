"""Demo mode: one shared, fictional account with sample forms (P2.2 Part A).

Off unless PV_DEMO_ENABLED=1. The demo account has no usable password, so it can only be
entered through this endpoint. Each visit resets the demo forms to the sample set.
"""

import secrets
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.http import HttpRequest, JsonResponse
from ninja.errors import HttpError

from accounts import audit
from accounts.auth_sessions import create_session, set_session_cookie
from accounts.models import User
from accounts.passwords import hash_password
from forms import jobs, storage
from forms.models import Form

DEMO_EMAIL = "demo@prontovoila.invalid"
SAMPLE_DIR = Path(__file__).parent / "demo_samples"
SAMPLE_FILES = ["rental_application_demo.pdf"]


def _demo_user() -> User:
    user, created = User.objects.get_or_create(
        email=DEMO_EMAIL,
        defaults={"password_hash": hash_password(secrets.token_urlsafe(48))},
    )
    return user


def _reset_forms(user: User) -> None:
    for form in Form.objects.filter(user=user):
        key = form.file_key
        form.delete()
        storage.delete(key)


def _seed_forms(user: User) -> None:
    for name in SAMPLE_FILES:
        data = (SAMPLE_DIR / name).read_bytes()
        key = storage.save(user.pk, data)
        with transaction.atomic():
            form = Form.objects.create(
                user=user,
                original_filename=name,
                content_type="application/pdf",
                file_key=key,
                file_type="pdf",
                size_bytes=len(data),
                sha256=secrets.token_hex(32),  # not a real digest; demo rows are not deduplicated
            )
            jobs.enqueue_detect(form)


def start_demo(request: HttpRequest) -> JsonResponse:
    from accounts.api import _user_json  # local import: api.py imports this module

    if not getattr(settings, "PV_DEMO_ENABLED", False):
        raise HttpError(404, "Not found")
    with transaction.atomic():
        user = _demo_user()
        _reset_forms(user)
        _seed_forms(user)
        audit.record(request, "demo_start", "user", str(user.pk), user=user)
    raw_token = create_session(user, request)
    response = JsonResponse(_user_json(user), status=200)
    set_session_cookie(response, raw_token)
    return response
