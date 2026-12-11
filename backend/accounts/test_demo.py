from pathlib import Path

import pytest
from django.test import Client, override_settings

from forms.models import Form, Job

DEMO = "/api/v1/auth/demo"
CSRF = "/api/v1/auth/csrf"


@pytest.fixture
def storage_dir(tmp_path: Path, settings) -> Path:  # type: ignore[no-untyped-def]
    settings.PV_STORAGE_DIR = str(tmp_path)
    return tmp_path


def _post_demo(client: Client) -> object:
    client.get(CSRF)
    token = client.cookies["csrftoken"].value
    return client.post(DEMO, HTTP_X_CSRFTOKEN=token)


@pytest.mark.django_db
def test_p22_demo_is_off_by_default(storage_dir: Path) -> None:
    response = _post_demo(Client())
    assert response.status_code == 404
    assert Form.objects.count() == 0


@pytest.mark.django_db
@override_settings(PV_DEMO_ENABLED=True)
def test_p22_demo_signs_in_and_seeds_one_sample_form(storage_dir: Path) -> None:
    client = Client()
    response = _post_demo(client)
    assert response.status_code == 200
    assert response.json()["email"] == "demo@prontovoila.invalid"
    assert "pv_session" in response.cookies
    forms = list(Form.objects.all())
    assert [f.original_filename for f in forms] == ["rental_application_demo.pdf"]
    assert Job.objects.filter(status=Job.Status.QUEUED).count() == 1


@pytest.mark.django_db
@override_settings(PV_DEMO_ENABLED=True)
def test_p22_second_visit_resets_demo_forms_instead_of_adding(storage_dir: Path) -> None:
    _post_demo(Client())
    _post_demo(Client())
    assert Form.objects.count() == 1
    assert len([p for p in storage_dir.rglob("*") if p.is_file()]) == 1


@pytest.mark.django_db
@override_settings(PV_DEMO_ENABLED=True)
def test_p22_demo_account_cannot_be_signed_into_with_a_password(storage_dir: Path) -> None:
    _post_demo(Client())
    response = Client().post(
        "/api/v1/auth/login",
        data={"email": "demo@prontovoila.invalid", "password": "password1234"},
        content_type="application/json",
    )
    assert response.status_code == 401


@pytest.mark.django_db
def test_p22_health_reports_whether_demo_is_on(settings) -> None:  # type: ignore[no-untyped-def]
    settings.PV_DEMO_ENABLED = False
    assert Client().get("/api/v1/health").json()["demo"] is False
    settings.PV_DEMO_ENABLED = True
    assert Client().get("/api/v1/health").json()["demo"] is True
