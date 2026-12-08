# 0002: Sign-in uses database sessions, not JWT

**Status:** Decided 18 Nov 2026 (Gaurav: "go with the cimpler option")

**Sources:** 0001-gate0-decisions.md (D5 auth, D14 security); backend design report 18 Nov 2026 (Session model with `revoked_at`).

## Context

D5 chose email + password sign-in. Two ways to keep a user signed in were on the table:

- **JWT:** a signed token the browser holds. The server checks the signature and does not look it up. It cannot be cancelled before it expires.
- **Database session:** a random ID in an HttpOnly cookie. The server stores it and checks it on each request.

## Decision

1. Sign-in creates a Session row and sets a random session ID in an HttpOnly, Secure, SameSite=Strict cookie.
2. The session expires 7 days after creation.
3. Logout, password change, and account deletion set `revoked_at` on the session(s). A revoked session stops working at once.
4. The session ID is stored only as a SHA-256 hash in the database.
5. No JWT, no refresh tokens.

## How it is checked

- Test: a session works until logout; after logout the same cookie returns 401.
- Test: a session older than 7 days returns 401.
- Test: the database holds only the hash, never the raw session ID.
- Test: password change revokes all other sessions for that user.

## Known limits

- Every request reads the database to check the session. Acceptable at beta scale; revisit if load demands it.

## Open points

- None for this record.
