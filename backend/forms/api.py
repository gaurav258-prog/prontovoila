"""Form endpoints (P1.2). Routes are scoped to the signed-in user; others' forms return 404."""

import hashlib
import logging
from urllib.parse import quote

from django.db import transaction
from django.http import HttpRequest, HttpResponse, JsonResponse
from ninja import File, Schema
from ninja.errors import HttpError
from ninja.files import UploadedFile

from accounts import audit
from accounts.api import api
from accounts.auth_sessions import user_for_request
from accounts.csrf import require_csrf
from accounts.models import User
from forms import crypto, export, jobs, storage
from forms.models import Form, FormField

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_VALUE_CHARS = 2000
MAX_EXPORT_PAGES = 300
logger = logging.getLogger(__name__)


class FieldValues(Schema):
    values: dict[str, str]


def _user(request: HttpRequest) -> User:
    user = user_for_request(request)
    if user is None:
        raise HttpError(401, "Not signed in")
    return user


def _own_form(user: User, form_id: int) -> Form:
    try:
        return Form.objects.get(pk=form_id, user=user, deleted_at__isnull=True)
    except Form.DoesNotExist as exc:
        raise HttpError(404, "Form not found") from exc


def _form_json(form: Form) -> dict[str, object]:
    return {
        "id": form.pk,
        "filename": form.original_filename,
        "status": form.status,
        "note": form.note,
        "error": form.error,
        "created_at": form.created_at.isoformat(),
    }


def _fields_json(form: Form) -> list[dict[str, object]]:
    rows = []
    for field in FormField.objects.filter(form=form).order_by("id"):
        value = (
            crypto.decrypt(bytes(field.value_encrypted), crypto.field_aad(form.pk, field.pk))
            if field.value_encrypted
            else None
        )
        rows.append(
            {
                "id": field.pk,
                "name": field.name,
                "label": field.label,
                "page": field.page,
                "kind": field.kind,
                "needs_review": field.needs_review,
                "value": value,
            }
        )
    return rows


@api.post("/forms", auth=None)
def upload(request: HttpRequest, file: File[UploadedFile]) -> JsonResponse:
    require_csrf(request)
    user = _user(request)
    data = file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HttpError(413, "File is larger than 20 MB")
    digest = hashlib.sha256(data).hexdigest()
    existing = Form.objects.filter(user=user, sha256=digest, deleted_at__isnull=True).first()
    if existing is not None:
        return JsonResponse({**_form_json(existing), "duplicate": True}, status=200)
    name = file.name or "upload"
    file_type = name.rsplit(".", 1)[-1].lower()[:10] if "." in name else ""
    key = storage.save(user.pk, data)
    with transaction.atomic():
        form = Form.objects.create(
            user=user,
            original_filename=name[:255],
            content_type=(file.content_type or "")[:100],
            file_key=key,
            file_type=file_type or "unknown",
            size_bytes=len(data),
            sha256=digest,
        )
        jobs.enqueue_detect(form)
        audit.record(request, "upload", "form", str(form.pk), user=user)
    return JsonResponse({**_form_json(form), "duplicate": False}, status=202)


@api.get("/forms", auth=None)
def list_forms(request: HttpRequest) -> JsonResponse:
    user = _user(request)
    forms = Form.objects.filter(user=user, deleted_at__isnull=True).order_by("-created_at")
    return JsonResponse([_form_json(form) for form in forms], safe=False)


@api.get("/forms/{form_id}", auth=None)
def get_form(request: HttpRequest, form_id: int) -> JsonResponse:
    form = _own_form(_user(request), form_id)
    return JsonResponse({**_form_json(form), "fields": _fields_json(form)})


@api.put("/forms/{form_id}", auth=None)
def save_values(request: HttpRequest, form_id: int, payload: FieldValues) -> JsonResponse:
    require_csrf(request)
    user = _user(request)
    form = _own_form(user, form_id)
    fields = {str(f.pk): f for f in FormField.objects.filter(form=form)}
    if any(len(value) > MAX_VALUE_CHARS for value in payload.values.values()):
        raise HttpError(422, f"Each value must be at most {MAX_VALUE_CHARS} characters")
    unknown = [key for key in payload.values if key not in fields]
    if unknown:
        raise HttpError(422, f"Unknown field ids: {', '.join(unknown)}")
    with transaction.atomic():
        for key, value in payload.values.items():
            fields[key].value_encrypted = crypto.encrypt(
                value, crypto.field_aad(form.pk, fields[key].pk)
            )
            fields[key].save(update_fields=["value_encrypted"])
        audit.record(request, "save", "form", str(form.pk), user=user)
    return JsonResponse({**_form_json(form), "fields": _fields_json(form)})


@api.delete("/forms/{form_id}", auth=None)
def delete_form(request: HttpRequest, form_id: int) -> HttpResponse:
    require_csrf(request)
    user = _user(request)
    form = _own_form(user, form_id)
    key = form.file_key
    with transaction.atomic():
        audit.record(request, "delete", "form", str(form.pk), user=user)
        form.delete()
    storage.delete(key)
    return HttpResponse(status=204)


@api.post("/forms/{form_id}/export", auth=None)
def export_form(request: HttpRequest, form_id: int) -> HttpResponse:
    require_csrf(request)
    user = _user(request)
    form = _own_form(user, form_id)
    if form.status != Form.Status.READY:
        raise HttpError(409, "This form is not ready to export yet")
    if form.file_type != "pdf":
        raise HttpError(409, "Export is only available for fillable PDF forms")
    try:
        pages = export.page_count(form)
        if pages > MAX_EXPORT_PAGES:
            raise HttpError(409, f"Forms over {MAX_EXPORT_PAGES} pages cannot be exported")
        data = export.filled_pdf(form)
    except HttpError:
        raise
    except Exception as exc:
        # Log the form id and error type only; the storage path must not reach the user.
        logger.error("export failed for form %s: %s", form.pk, type(exc).__name__)
        audit.record(request, "export_failed", "form", str(form.pk), user=user)
        raise HttpError(500, "Could not export this form") from None
    # Audit only after success; a failed attempt is recorded above, outside any rollback.
    audit.record(request, "export", "form", str(form.pk), user=user)
    response = HttpResponse(data, content_type="application/pdf")
    name = form.original_filename or "form.pdf"
    response["Content-Disposition"] = f"attachment; filename*=UTF-8''{quote(name)}"
    response["Cache-Control"] = "no-store"
    return response
