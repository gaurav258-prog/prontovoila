# Running ProntoVoilà on any host

The app is a container image (`backend/Dockerfile`) plus a static frontend build (`npm run build`, output in `dist/`). Nothing in the code depends on one hosting provider. All settings are environment variables.

## Roles

| Role | Command | Notes |
|---|---|---|
| Web API | `gunicorn config.wsgi:application --bind 0.0.0.0:8000` (the image default) | Put behind HTTPS. Upload limit at the proxy must be at least 21 MB. |
| Job worker | `python manage.py run_worker` | Same image, run as a second container or process. Reads files and stores fields. |
| Migrations | `python manage.py migrate` | Run once per release, before the web role starts. |
| Queue check | `python manage.py queue_stats` | Prints queue depth, oldest waiting job, recent failures, stuck jobs. |

## Environment variables

| Name | Required | Purpose |
|---|---|---|
| `PV_SECRET_KEY` | yes | Django secret key. |
| `PV_FIELD_KEY` | yes | Base64 of 32 random bytes. Encrypts form values. Losing it loses the values. |
| `PV_DB_HOST`, `PV_DB_PORT`, `PV_DB_NAME`, `PV_DB_USER`, `PV_DB_PASSWORD` | yes | PostgreSQL 17. |
| `PV_ALLOWED_HOSTS` | yes | Comma-separated host names the app answers to. |
| `PV_STORAGE_DIR` | yes | Where uploaded files are kept. Must be private to the app. |
| `PV_OCR_LANGS` | no | Tesseract languages for scanned images, e.g. `eng+deu`. |
| `PV_DEMO_ENABLED` | no | `1` shows "Try the demo" and allows the demo account. Keep `0` in production with real data. |
| `PV_DEBUG` | no | Must be unset in production. |

## Demo

With `PV_DEMO_ENABLED=1`, the sign-in page shows "Try the demo". It signs in a shared, fictional account with one sample form and resets its forms on each visit. The demo account has no password, so it cannot be used from the normal sign-in form.

## Before real personal data

Not yet done (see the security page): HTTPS everywhere, a separate database login for the app (`pv_app`), private file storage, backups with a tested restore, and an independent security review.
