import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = os.environ.get("PV_DEBUG", "0") == "1"
SECRET_KEY = os.environ.get("PV_SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("PV_SECRET_KEY must be set unless PV_DEBUG=1")
    SECRET_KEY = "dev-only-insecure-key"
ALLOWED_HOSTS = [
    h for h in os.environ.get("PV_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h
]

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "accounts.apps.AccountsConfig",
    "forms.apps.FormsConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("PV_DB_NAME", "prontovoila"),
        "USER": os.environ.get("PV_DB_USER", "prontovoila"),
        "PASSWORD": os.environ.get("PV_DB_PASSWORD", ""),
        "HOST": os.environ.get("PV_DB_HOST", "localhost"),
        "PORT": os.environ.get("PV_DB_PORT", "5432"),
        "CONN_MAX_AGE": int(os.environ.get("PV_DB_CONN_MAX_AGE", "60")),
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
TIME_ZONE = "UTC"
LANGUAGE_CODE = "en-gb"
STATIC_URL = "static/"

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_SAMESITE = "Strict"
CSRF_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SAMESITE = "Strict"

PV_DEMO_ENABLED = os.environ.get("PV_DEMO_ENABLED", "0") == "1"
PV_STORAGE_DIR = os.environ.get("PV_STORAGE_DIR", str(BASE_DIR / "var" / "uploads"))
PV_FIELD_KEY = os.environ.get("PV_FIELD_KEY", "")
PV_OCR_LANGS = os.environ.get("PV_OCR_LANGS", "eng")
