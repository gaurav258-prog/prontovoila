"""Explicit CSRF check for state-changing API routes (Ninja views are csrf_exempt by default)."""

from collections.abc import Callable

from django.http import HttpRequest, HttpResponse
from django.middleware.csrf import CsrfViewMiddleware, get_token
from ninja.errors import HttpError


def _no_view(request: HttpRequest) -> HttpResponse:
    return HttpResponse(status=200)


_checker = CsrfViewMiddleware(get_response=_no_view)
_passthrough: Callable[..., HttpResponse] = lambda request, *args, **kwargs: HttpResponse()  # noqa: E731


def require_csrf(request: HttpRequest) -> None:
    if _checker.process_view(request, _passthrough, (), {}) is not None:
        raise HttpError(403, "CSRF check failed")


def issue_token(request: HttpRequest) -> None:
    # Setting the cookie happens in the CSRF middleware's response step.
    get_token(request)
