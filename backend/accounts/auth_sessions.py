"""Database sessions (decision 0002).

The raw session ID lives only in the browser cookie. The database holds
its SHA-256 hash, so a leaked table cannot be replayed as a cookie.
"""

import hashlib
import secrets
from datetime import timedelta

from django.http import HttpRequest, HttpResponse
from django.utils import timezone

from accounts.models import Session, User

COOKIE_NAME = "pv_session"
SESSION_LIFETIME = timedelta(days=7)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_session(user: User, request: HttpRequest) -> str:
    raw_token = secrets.token_urlsafe(32)
    now = timezone.now()
    Session.objects.create(
        user=user,
        token_hash=hash_token(raw_token),
        expires_at=now + SESSION_LIFETIME,
        ip=request.META.get("REMOTE_ADDR") or None,
        user_agent=request.META.get("HTTP_USER_AGENT", "")[:500],
    )
    return raw_token


def user_for_request(request: HttpRequest) -> User | None:
    raw_token = request.COOKIES.get(COOKIE_NAME)
    if not raw_token:
        return None
    session = (
        Session.objects.select_related("user")
        .filter(
            token_hash=hash_token(raw_token),
            revoked_at__isnull=True,
            expires_at__gt=timezone.now(),
            user__deleted_at__isnull=True,
        )
        .first()
    )
    return session.user if session else None


def revoke_request_session(request: HttpRequest) -> None:
    raw_token = request.COOKIES.get(COOKIE_NAME)
    if raw_token:
        Session.objects.filter(token_hash=hash_token(raw_token), revoked_at__isnull=True).update(
            revoked_at=timezone.now()
        )


def set_session_cookie(response: HttpResponse, raw_token: str) -> None:
    response.set_cookie(
        COOKIE_NAME,
        raw_token,
        max_age=int(SESSION_LIFETIME.total_seconds()),
        httponly=True,
        secure=True,
        samesite="Strict",
        path="/",
    )


def clear_session_cookie(response: HttpResponse) -> None:
    response.delete_cookie(COOKIE_NAME, path="/", samesite="Strict")
