# 0005 — Database roles and credentials

**Status:** Decided 9 Dec 2026, under Gaurav's delegation ("make the most effective market practice decision").
Gaurav's later words: no passwords created now; the user-access module will handle roles for users.

## Context

The app currently connects as the table owner (`prontovoila`). The `pv_app` grants and the REVOKE in migration 0002 therefore enforce nothing at runtime. Audit append-only protection rests on the trigger in migration 0005, which the owner can drop. Found in review of P1.1 (High 1).

## Decision

Three database roles, the standard model for PostgreSQL apps:

| Role | Login | Owns objects | Used by | Rights |
|---|---|---|---|---|
| `pv_owner` | no | yes | nobody directly | owns the schema |
| `pv_migrate` | yes | no (member of `pv_owner`) | release job only | runs migrations |
| `pv_app` | yes | no | the running app | SELECT/INSERT/UPDATE/DELETE on app tables; SELECT/INSERT only on `accounts_auditevent` |

Rules:

1. The app never connects as the owner or the migration role.
2. `ALTER DEFAULT PRIVILEGES` grants `pv_app` rights on new tables automatically, so later tables (forms, jobs) cannot silently fail or fall outside the model.
3. Credentials come from the environment at deploy time (`PV_DB_USER`, `PV_DB_PASSWORD`). They are never stored in the repo or in `.env` files committed to git. The secret store is chosen at hosting time.
4. Rotation uses two login roles that alternate, so a rotation does not break the running app.
5. Production requires TLS (`sslmode=require`).
6. Go-live gate: `pv_app` login exists and the suite passes when run as `pv_app`. Before any production data.

## Now vs later

- **Now (no password created):** add `ALTER DEFAULT PRIVILEGES`; add a test that runs the suite as `pv_app`; make missing `PV_SECRET_KEY` fatal outside development; set `CONN_MAX_AGE`.
- **Go-live gate:** create the `pv_app` and `pv_migrate` logins with passwords entered by Gaurav; set the secret store.
- **Later (user-access module):** application users and their permissions. This is separate from database roles.

## Why

- Least privilege: a stolen app credential cannot change the schema or rewrite audit history.
- Standard practice across managed PostgreSQL providers and frameworks; no custom mechanism to maintain.
- Trigger in 0005 stays as a second layer, not the only one.

## Known limits

- Dev runs as the owner until the logins exist (accepted, Gaurav's decision of 9 Dec).
- Rotation automation depends on the hosting provider, chosen later.
