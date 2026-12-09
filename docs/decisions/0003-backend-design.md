# 0003: Phase 1 backend design (provider-agnostic)

**Status:** Decided 8 Dec 2026 (Gaurav: "1. ok, 2. yes" — upload uses polling; approve 0003 with provider-neutral hosting and Argon2id)

**Sources:** 0001-gate0-decisions.md (D1–D16); 0002-session-auth.md (database sessions); backend and frontend design reports of 17–18 Nov 2026 (reviewed; claims not yet checked against code).

## Context

Phase 1 is a Django 6.1 + Django Ninja backend with PostgreSQL 17, serving the existing React frontend. The earlier agent design named AWS, Fly.io, Redis and Celery. Cloud is not yet chosen (D13/D14), so this design uses only standard parts that run on any host.

## Decision

1. **Runtime:** Django 6.1, Django Ninja for the API, Gunicorn behind any reverse proxy. Containers, so it runs on any provider.
2. **Database:** PostgreSQL 17, the only data store. No Redis.
3. **Sign-in:** email + password, hashed with Argon2id (or bcrypt if Argon2 is not available). Sessions per 0002.
4. **Background work** (form detection): a `Job` table in PostgreSQL, polled by a worker process. No Celery and no broker. Replaceable later without changing the API.
5. **File storage:** S3-compatible object storage via `django-storages`; local disk in development. Any provider with an S3 API works.
6. **Encryption at rest (D14, app level):** field values marked as personal data are encrypted with AES-256-GCM in a small service module. The key comes from an environment variable (`PV_FIELD_KEY`), not derived from Django's `SECRET_KEY`. Encrypted fields are not searchable; lookups use plaintext columns only where needed (email, form id, user id).
7. **Calls to Claude:** only from the backend, using a key from the environment. Nothing in the frontend bundle.
8. **Rate limits:** per user, stored in PostgreSQL, same rules as the 0001 tiers pending D8.

## Endpoints

Proposed Phase 1 set (the reports disagreed on count, 10 vs 11; this is the reconciled list):

| Method | Path | Purpose |
|---|---|---|
| POST | /api/v1/auth/signup | create account, start session |
| POST | /api/v1/auth/login | start session |
| POST | /api/v1/auth/logout | revoke current session |
| GET | /api/v1/auth/me | current user |
| POST | /api/v1/forms | upload PDF, returns 202 + form id |
| GET | /api/v1/forms | list own forms |
| GET | /api/v1/forms/{id} | form, status, fields |
| PUT | /api/v1/forms/{id} | save edited field values |
| POST | /api/v1/forms/{id}/export | generate filled PDF |
| DELETE | /api/v1/forms/{id} | delete form |
| GET | /api/v1/gdpr/export | user's data as a download |
| DELETE | /api/v1/account | delete account (soft, per D9) |
| GET | /api/v1/health | liveness, no auth |

## Data model (Phase 1)

- `User`: id, email (unique, lowercased), password_hash, status, created_at, deleted_at.
- `Session`: id, user, token_hash (SHA-256), expires_at, revoked_at, ip, user_agent, created_at.
- `Form`: id, user, original_filename, file_key (object storage), sha256, status (uploaded / detecting / ready / error), created_at.
- `FormField`: id, form, name, label, page, kind, value (encrypted), confidence.
- `Job`: id, kind, status, payload, attempts, locked_at, finished_at, error.
- `AuditEvent`: id, user, action, object_type, object_id, ip, created_at. Append-only; no update or delete from application code.

Tax tables are Phase 2 and are not in this record.

## How it is checked

- Session tests: works after login; 401 after logout; 401 after 7 days; password change revokes other sessions; only the hash is stored.
- Encryption tests: a stored field value is not readable in raw SQL; round trip restores it; wrong key fails.
- Upload tests: 202 returned before detection finishes; worker moves job to ready; second upload of the same file is detected by sha256.
- Isolation tests: user A cannot read, edit, export or delete user B's form (expect 404).
- Audit tests: each write endpoint writes one AuditEvent; AuditEvent rows cannot be updated or deleted by the app role.
- Rate limit test: over the free limit returns 429 with the reset time.
- Each test runs against real PostgreSQL, not SQLite.

## Known limits

- The database-polled job queue is simple but slower than a message broker at high volume. Revisit when volume needs it.
- Every request reads the session row. Acceptable at beta scale.
- Field encryption key rotation is not built in Phase 1. Plan a re-encrypt script before first production data.

## Deployment requirements (must hold before production data)

1. **Upload size at the proxy:** the app rejects files over 20 MiB (413). The reverse proxy must also cap request bodies so oversize uploads never reach Django. Set it a little above 20 MiB to allow for multipart overhead, e.g. `client_max_body_size 21m;` (nginx) or `request_body { max_size 21MB }` (Caddy).
2. **Gunicorn:** run with a request timeout and a worker count set from the host's CPU and memory. Detection runs in child processes with a 60 s limit (0003 known limits; see forms/detect_runner.py).
3. **TLS everywhere** and `Strict-Transport-Security` at the proxy. Session cookies are already Secure.
4. **Secrets:** `PV_SECRET_KEY` and `PV_FIELD_KEY` from the host's secret store, never in the repo. Rotate the Anthropic key first (it is in git history at 1429d1e).
5. **Database logins:** `pv_app` and `pv_migrate` created with passwords entered by Gaurav (0005 go-live gate). The app must run its suite as `pv_app` before production data.
6. **Object storage:** private bucket, no public access. Local `PV_STORAGE_DIR` is development only.
7. **Worker:** `manage.py run_worker` runs as its own process or container.

## Open points

1. **Hosting provider:** Gaurav, before staging. Design stays provider-neutral until then. (Decided: agnostic for now.)
2. **Password hashing:** Argon2id, via `argon2-cffi`. (Decided: Argon2id.)
3. **Upload and polling:** upload returns at once; the client polls for progress. (Decided: polling.)
4. **JWT dropped:** confirmed by 0002.
5. **Staging URL and Vercel setup:** Gaurav, when a provider is chosen.
