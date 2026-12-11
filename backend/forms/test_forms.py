import base64
import io
import shutil
import zipfile
from datetime import timedelta
from pathlib import Path

import pytest
from cryptography.exceptions import InvalidTag
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import Client
from django.utils import timezone

from accounts.models import AuditEvent
from forms import crypto, detect, jobs, storage
from forms.models import Form, FormField, Job

FIXTURES = Path(__file__).parent / "fixtures"
PASSWORD = "correct horse battery"


@pytest.fixture(autouse=True)
def storage_dir(settings, tmp_path):  # type: ignore[no-untyped-def]
    settings.PV_STORAGE_DIR = str(tmp_path / "uploads")
    yield Path(settings.PV_STORAGE_DIR)
    shutil.rmtree(settings.PV_STORAGE_DIR, ignore_errors=True)


def _signed_in(email: str) -> Client:
    client = Client()
    client.post(
        "/api/v1/auth/signup",
        data={"email": email, "password": PASSWORD},
        content_type="application/json",
    )
    client.post(
        "/api/v1/auth/login",
        data={"email": email, "password": PASSWORD},
        content_type="application/json",
    )
    return client


def _upload(client: Client, name: str, data: bytes) -> object:
    return client.post("/api/v1/forms", data={"file": SimpleUploadedFile(name, data)})


def _pdf() -> bytes:
    return (FIXTURES / "fillable_sample.pdf").read_bytes()


def _docx(document_xml: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("word/document.xml", document_xml)
    return buffer.getvalue()


W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


@pytest.mark.django_db
def test_f1_upload_returns_202_and_stores_the_file(storage_dir: Path) -> None:
    client = _signed_in("f1@example.com")
    response = _upload(client, "form.pdf", _pdf())
    assert response.status_code == 202  # type: ignore[attr-defined]
    form = Form.objects.get()
    assert form.status == Form.Status.UPLOADED
    assert (storage_dir / form.file_key).exists()


@pytest.mark.django_db
def test_f2_upload_while_signed_out_is_refused() -> None:
    response = _upload(Client(), "form.pdf", _pdf())
    assert response.status_code == 401  # type: ignore[attr-defined]
    assert not Form.objects.exists()


@pytest.mark.django_db
def test_f3_oversized_file_refused_but_any_type_accepted() -> None:
    client = _signed_in("f3@example.com")
    too_big = _upload(client, "big.bin", b"0" * (20 * 1024 * 1024 + 1))
    assert too_big.status_code == 413  # type: ignore[attr-defined]
    assert _upload(client, "notes.txt", b"hello").status_code == 202  # type: ignore[attr-defined]


@pytest.mark.django_db
def test_f4_worker_detects_pdf_fields_and_marks_ready() -> None:
    client = _signed_in("f4@example.com")
    _upload(client, "form.pdf", _pdf())
    assert jobs.run_one() is True
    form = Form.objects.get()
    assert form.status == Form.Status.READY
    assert FormField.objects.filter(form=form).count() == 44


@pytest.mark.django_db
def test_f5_corrupt_pdf_goes_to_error_and_job_records_attempt() -> None:
    client = _signed_in("f5@example.com")
    _upload(client, "broken.pdf", b"this is not a pdf")
    jobs.run_one()
    form = Form.objects.get()
    assert form.status == Form.Status.ERROR
    assert form.error
    job = Job.objects.get()
    assert job.status == Job.Status.FAILED
    assert job.attempts == 1


@pytest.mark.django_db
def test_f6_same_file_twice_is_recognised_by_hash() -> None:
    client = _signed_in("f6@example.com")
    _upload(client, "form.pdf", _pdf())
    again = _upload(client, "copy.pdf", _pdf())
    assert again.status_code == 200  # type: ignore[attr-defined]
    assert again.json()["duplicate"] is True  # type: ignore[attr-defined]
    assert Form.objects.count() == 1


@pytest.mark.django_db
def test_f7_saved_value_reads_back_the_same() -> None:
    client = _signed_in("f7@example.com")
    _upload(client, "form.pdf", _pdf())
    jobs.run_one()
    form_id = Form.objects.get().pk
    field = FormField.objects.filter(form_id=form_id).first()
    assert field is not None
    client.put(
        f"/api/v1/forms/{form_id}",
        data={"values": {str(field.pk): "Gaurav"}},
        content_type="application/json",
    )
    body = client.get(f"/api/v1/forms/{form_id}").json()  # type: ignore[attr-defined]
    saved = next(f for f in body["fields"] if f["id"] == field.pk)
    assert saved["value"] == "Gaurav"


@pytest.mark.django_db
def test_f8_raw_database_does_not_hold_plaintext() -> None:
    client = _signed_in("f8@example.com")
    _upload(client, "form.pdf", _pdf())
    jobs.run_one()
    form_id = Form.objects.get().pk
    field = FormField.objects.filter(form_id=form_id).first()
    assert field is not None
    client.put(
        f"/api/v1/forms/{form_id}",
        data={"values": {str(field.pk): "SECRET-VALUE-123"}},
        content_type="application/json",
    )
    with connection.cursor() as cursor:
        cursor.execute("select value_encrypted from forms_formfield where id = %s", [field.pk])
        raw = bytes(cursor.fetchone()[0])
    assert b"SECRET-VALUE-123" not in raw


def test_f9_wrong_key_fails_loudly(settings) -> None:  # type: ignore[no-untyped-def]
    aad = crypto.field_aad(1, 1)
    blob = crypto.encrypt("value", aad)
    assert crypto.decrypt(blob, aad) == "value"
    settings.PV_FIELD_KEY = base64.b64encode(b"\x01" * 32).decode()
    with pytest.raises(InvalidTag):
        crypto.decrypt(blob, aad)


def test_ciphertext_cannot_be_moved_to_another_field(settings) -> None:  # type: ignore[no-untyped-def]
    blob = crypto.encrypt("value", crypto.field_aad(1, 1))
    with pytest.raises(InvalidTag):
        crypto.decrypt(blob, crypto.field_aad(1, 2))


def test_docx_zip_bomb_is_refused(tmp_path: Path) -> None:
    huge = b"<w:document/>" + b" " * (60 * 1024 * 1024)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("word/document.xml", huge)
    path = tmp_path / "bomb.docx"
    path.write_bytes(buffer.getvalue())
    with pytest.raises(ValueError, match="too large or too compressed"):
        detect.detect(path, "docx")


@pytest.mark.django_db
def test_f10_other_users_form_is_not_visible_or_changeable() -> None:
    owner = _signed_in("owner@example.com")
    _upload(owner, "form.pdf", _pdf())
    jobs.run_one()
    form_id = Form.objects.get().pk
    other = _signed_in("other@example.com")
    assert other.get(f"/api/v1/forms/{form_id}").status_code == 404  # type: ignore[attr-defined]
    assert other.delete(f"/api/v1/forms/{form_id}").status_code == 404  # type: ignore[attr-defined]
    assert (
        other.put(
            f"/api/v1/forms/{form_id}", data={"values": {}}, content_type="application/json"
        ).status_code
        == 404
    )  # type: ignore[attr-defined]
    assert Form.objects.filter(pk=form_id).exists()


@pytest.mark.django_db
def test_f11_each_write_writes_one_audit_event() -> None:
    client = _signed_in("f11@example.com")
    before = AuditEvent.objects.count()
    _upload(client, "form.pdf", _pdf())
    assert AuditEvent.objects.count() == before + 1
    jobs.run_one()
    form_id = Form.objects.get().pk
    field = FormField.objects.filter(form_id=form_id).first()
    assert field is not None
    client.put(
        f"/api/v1/forms/{form_id}",
        data={"values": {str(field.pk): "x"}},
        content_type="application/json",
    )
    assert AuditEvent.objects.count() == before + 2
    client.delete(f"/api/v1/forms/{form_id}")
    assert AuditEvent.objects.count() == before + 3


@pytest.mark.django_db
def test_f12_delete_removes_row_fields_and_stored_file(storage_dir: Path) -> None:
    client = _signed_in("f12@example.com")
    _upload(client, "form.pdf", _pdf())
    jobs.run_one()
    form = Form.objects.get()
    stored = storage_dir / form.file_key
    assert stored.exists()
    assert client.delete(f"/api/v1/forms/{form.pk}").status_code == 204  # type: ignore[attr-defined]
    assert not Form.objects.exists()
    assert not FormField.objects.exists()
    assert not stored.exists()


@pytest.mark.django_db
def test_word_content_controls_are_detected(tmp_path: Path) -> None:
    body = (
        f'<w:document {W}><w:body><w:sdt><w:sdtPr><w:alias w:val="Full name"/>'
        '<w:tag w:val="full_name"/></w:sdtPr></w:sdt></w:body></w:document>'
    )
    path = tmp_path / "form.docx"
    path.write_bytes(_docx(body))
    fields, note = detect.detect(path, "docx")
    assert [f.name for f in fields] == ["full_name"]
    assert fields[0].label == "Full name"
    assert note == ""


@pytest.mark.django_db
def test_unsupported_type_is_stored_with_no_fields() -> None:
    client = _signed_in("other-type@example.com")
    _upload(client, "data.bin", b"\x00\x01")
    jobs.run_one()
    form = Form.objects.get()
    assert form.status == Form.Status.READY
    assert form.note == "No field detection for this file type"
    assert not FormField.objects.exists()


def test_storage_refuses_keys_that_escape_the_root(storage_dir: Path) -> None:
    with pytest.raises(ValueError):
        storage.path_for("../../etc/passwd")


def test_image_ocr_detects_label_with_colon(tmp_path: Path) -> None:
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (600, 120), "white")
    ImageDraw.Draw(image).text((20, 40), "Name:", fill="black")
    path = tmp_path / "scan.png"
    image.save(path)
    fields, note = detect.detect(path, "png")
    assert any(f.label == "Name" and f.needs_review for f in fields)
    assert "review" in note


@pytest.mark.django_db
def test_stale_running_job_is_requeued_and_run() -> None:
    client = _signed_in("stale@example.com")
    _upload(client, "form.pdf", _pdf())
    job = Job.objects.get()
    job.status = Job.Status.RUNNING
    job.locked_at = timezone.now() - timedelta(hours=1)
    job.save()
    assert jobs.run_one() is True
    assert Form.objects.get().status == Form.Status.READY


@pytest.mark.django_db
def test_job_whose_worker_keeps_dying_is_failed_not_retried_forever() -> None:
    client = _signed_in("dying@example.com")
    _upload(client, "form.pdf", _pdf())
    job = Job.objects.get()
    job.status = Job.Status.RUNNING
    job.attempts = jobs.MAX_ATTEMPTS
    job.locked_at = timezone.now() - timedelta(hours=1)
    job.save()
    assert jobs.run_one() is False  # nothing left to run
    job.refresh_from_db()
    assert job.status == Job.Status.FAILED
    assert Form.objects.get().status == Form.Status.ERROR


@pytest.mark.django_db
def test_slow_worker_that_finished_is_not_overwritten_as_failed() -> None:
    client = _signed_in("slow@example.com")
    _upload(client, "form.pdf", _pdf())
    job = Job.objects.get()
    job.status = Job.Status.DONE  # the slow worker finished just before the sweep
    job.attempts = jobs.MAX_ATTEMPTS
    job.locked_at = timezone.now() - timedelta(hours=1)
    job.save()
    jobs.run_one()
    job.refresh_from_db()
    assert job.status == Job.Status.DONE


@pytest.mark.django_db
def test_failure_message_has_no_storage_path() -> None:
    client = _signed_in("leak@example.com")
    _upload(client, "broken.pdf", b"not a pdf")
    jobs.run_one()
    error = Form.objects.get().error
    assert error == "Could not read this file"
    assert "uploads" not in error and "/" not in error


def _ready_form_with_values(client: Client, values: dict[str, str]) -> int:
    _upload(client, "form.pdf", _pdf())
    jobs.run_one()
    form_id = Form.objects.get().pk
    fields = {f.name: f.pk for f in FormField.objects.filter(form_id=form_id)}
    payload = {"values": {str(fields[name]): value for name, value in values.items()}}
    if payload["values"]:
        client.put(f"/api/v1/forms/{form_id}", data=payload, content_type="application/json")
    return form_id


@pytest.mark.django_db
def test_e1_export_contains_saved_values() -> None:
    from pypdf import PdfReader

    client = _signed_in("e1@example.com")
    form_id = _ready_form_with_values(client, {})
    field_name = next(iter(FormField.objects.filter(form_id=form_id))).name
    field = FormField.objects.get(form_id=form_id, name=field_name)
    client.put(
        f"/api/v1/forms/{form_id}",
        data={"values": {str(field.pk): "Gaurav"}},
        content_type="application/json",
    )
    response = client.post(f"/api/v1/forms/{form_id}/export")
    assert response.status_code == 200  # type: ignore[attr-defined]
    assert response["Content-Type"] == "application/pdf"  # type: ignore[attr-defined]
    reader = PdfReader(io.BytesIO(response.content))  # type: ignore[attr-defined]
    assert str((reader.get_fields() or {})[field_name].get("/V", "")) == "Gaurav"


@pytest.mark.django_db
def test_e2_export_while_signed_out_is_refused() -> None:
    client = _signed_in("e2a@example.com")
    form_id = _ready_form_with_values(client, {})
    assert Client().post(f"/api/v1/forms/{form_id}/export").status_code == 401  # type: ignore[attr-defined]


@pytest.mark.django_db
def test_e3_export_of_another_users_form_is_404() -> None:
    owner = _signed_in("e3a@example.com")
    form_id = _ready_form_with_values(owner, {})
    assert owner.post(f"/api/v1/forms/{form_id}/export").status_code == 200  # type: ignore[attr-defined]
    other = _signed_in("e3b@example.com")
    assert other.post(f"/api/v1/forms/{form_id}/export").status_code == 404  # type: ignore[attr-defined]


@pytest.mark.django_db
def test_e4_form_not_ready_is_409() -> None:
    client = _signed_in("e4@example.com")
    _upload(client, "form.pdf", _pdf())
    form_id = Form.objects.get().pk
    assert client.post(f"/api/v1/forms/{form_id}/export").status_code == 409  # type: ignore[attr-defined]


@pytest.mark.django_db
def test_e5_non_pdf_export_is_409() -> None:
    client = _signed_in("e5@example.com")
    _upload(client, "notes.txt", b"hello")
    jobs.run_one()
    form_id = Form.objects.get().pk
    assert client.post(f"/api/v1/forms/{form_id}/export").status_code == 409  # type: ignore[attr-defined]


@pytest.mark.django_db
def test_e6_export_writes_one_audit_event() -> None:
    client = _signed_in("e6@example.com")
    form_id = _ready_form_with_values(client, {})
    before = AuditEvent.objects.filter(action="export").count()
    client.post(f"/api/v1/forms/{form_id}/export")
    assert AuditEvent.objects.filter(action="export").count() == before + 1


@pytest.mark.django_db
def test_e7_plaintext_not_in_database_or_on_disk(storage_dir: Path) -> None:
    client = _signed_in("e7@example.com")
    form_id = _ready_form_with_values(client, {})
    field = FormField.objects.filter(form_id=form_id).first()
    assert field is not None
    client.put(
        f"/api/v1/forms/{form_id}",
        data={"values": {str(field.pk): "PLAIN-E7-VALUE"}},
        content_type="application/json",
    )
    exported = client.post(f"/api/v1/forms/{form_id}/export")
    assert exported.status_code == 200  # type: ignore[attr-defined]
    with connection.cursor() as cursor:
        cursor.execute("select value_encrypted from forms_formfield where id = %s", [field.pk])
        assert b"PLAIN-E7-VALUE" not in bytes(cursor.fetchone()[0])
    for path in storage_dir.rglob("*"):
        if path.is_file():
            assert b"PLAIN-E7-VALUE" not in path.read_bytes()


@pytest.mark.django_db
def test_e8_partly_filled_form_exports_with_empty_fields_empty() -> None:
    from pypdf import PdfReader

    client = _signed_in("e8@example.com")
    form_id = _ready_form_with_values(client, {})
    field = FormField.objects.filter(form_id=form_id).first()
    assert field is not None
    client.put(
        f"/api/v1/forms/{form_id}",
        data={"values": {str(field.pk): "only-one"}},
        content_type="application/json",
    )
    response = client.post(f"/api/v1/forms/{form_id}/export")
    assert response.status_code == 200  # type: ignore[attr-defined]
    fields = PdfReader(io.BytesIO(response.content)).get_fields() or {}  # type: ignore[attr-defined]
    filled = [k for k, v in fields.items() if str(v.get("/V", "")) not in ("", "None")]
    assert filled == [field.name]


@pytest.mark.django_db
def test_csrf_enforced_on_state_changing_routes() -> None:
    client = Client(enforce_csrf_checks=True)
    response = client.post(
        "/api/v1/auth/signup",
        data={"email": "csrf@example.com", "password": PASSWORD},
        content_type="application/json",
    )
    assert response.status_code == 403  # type: ignore[attr-defined]
    client.get("/api/v1/auth/csrf")
    token = client.cookies["csrftoken"].value
    response = client.post(
        "/api/v1/auth/signup",
        data={"email": "csrf@example.com", "password": PASSWORD},
        content_type="application/json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert response.status_code == 201  # type: ignore[attr-defined]


@pytest.mark.django_db
def test_value_over_limit_is_refused() -> None:
    client = _signed_in("cap@example.com")
    form_id = _ready_form_with_values(client, {})
    field = FormField.objects.filter(form_id=form_id).first()
    assert field is not None
    response = client.put(
        f"/api/v1/forms/{form_id}",
        data={"values": {str(field.pk): "x" * 2001}},
        content_type="application/json",
    )
    assert response.status_code == 422  # type: ignore[attr-defined]


class _StopWorker(BaseException):
    """Ends run_forever in tests. BaseException, so the worker error handler cannot catch it."""


def test_p22_idle_worker_backs_off_then_resets_on_work(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    waits: list[float] = []
    results = iter([False] * 6 + [True, False, "stop"])

    def fake_run_one() -> bool:
        value = next(results)
        if value == "stop":
            raise _StopWorker
        return value

    monkeypatch.setattr(jobs, "run_one", fake_run_one)
    monkeypatch.setattr(jobs.time, "sleep", lambda s: waits.append(s))
    with pytest.raises(_StopWorker):
        jobs.run_forever(poll_seconds=2.0, max_wait_seconds=30.0)
    # six idle polls back off 2,4,8,16,30,30; a job resets the wait to 2 for the next idle poll
    assert waits == [2.0, 4.0, 8.0, 16.0, 30.0, 30.0, 2.0]


@pytest.mark.django_db
def test_p22_queue_stats_reports_depth_oldest_and_failures() -> None:
    Job.objects.create(kind=jobs.KIND_DETECT, payload={"form_id": 1})
    old = Job.objects.create(kind=jobs.KIND_DETECT, payload={"form_id": 2})
    Job.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(minutes=9))
    Job.objects.create(
        kind=jobs.KIND_DETECT, payload={}, status=Job.Status.FAILED, finished_at=timezone.now()
    )
    stats = jobs.queue_stats()
    assert stats["queued"] == 2
    assert stats["oldest_queued_seconds"] >= 9 * 60
    assert stats["failed_last_hour"] == 1
    assert stats["stale_running"] == 0
