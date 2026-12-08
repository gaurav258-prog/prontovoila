from django.http import HttpRequest

from accounts.models import AuditEvent, User


def record(
    request: HttpRequest,
    action: str,
    object_type: str,
    object_id: str,
    user: User | None = None,
) -> None:
    AuditEvent.objects.create(
        user=user,
        action=action,
        object_type=object_type,
        object_id=object_id,
        ip=request.META.get("REMOTE_ADDR") or None,
    )
