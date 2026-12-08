# Security Status

This document lists the security controls of the VORQEN backend, their verification status, and known limitations. It is updated with each change.

## Implemented and verified by tests

- Password hashing with Argon2id; legacy Scrypt hashes are upgraded on successful login.
- Login rate limiting by email and by IP (in memory).
- CSRF protection for all state-changing requests (token in session, X-CSRF-Token header).
- Session cookie is Secure in production (VORQEN_ENV=production).
- Session secret is read from VORQEN_SECRET_KEY in production; the app refuses to start without it.
- Registration does not create a session and returns the same response for new and existing emails.
- Organization data isolation for list, create, update, and delete.
- Role-based access control (admin, analyst, viewer).
- Input validation returns 400 for missing required fields.
- Registration writes organization and user in one transaction (rollback on failure).
- Logout invalidates the session; inactive users cannot log in or keep access.
- Login runs a password hash check even for unknown emails, so the same hash work is done for both cases. This is verified by a test that checks the call, not by measuring exact timing.

## Known limitations (not yet fixed)

- Rate limiting state is in memory and resets on restart. Multi-process deployments need a shared store (Redis or database).
- Client IP is read from the direct connection. Behind a reverse proxy, the proxy must be configured to pass the real IP.
- Session cookie Secure flag depends on VORQEN_ENV being set correctly at deployment.
- The application runs on the Flask development server; production needs a WSGI server behind HTTPS.
- Backup and restore are covered by automated tests.
- No independent security review has been performed.

## Reporting

If you find a security issue, do not open a public issue. Email me at mehdi.ghaffari206@gmail.com for private reporting.

## Static analysis (Bandit 1.9.4)

- Bandit reported 6 Medium findings (B608, SQL built with an f-string) in backend/app/models.py. All six insert only the table name. The table name is checked twice against a fixed allow-list: valid_table in routes.py and _safe_table in models.py. Field names come from ALLOWED_FIELDS, and all values are passed as query parameters. The six lines are marked with nosec B608 and treated as false positives.
- After marking, Bandit reports 0 Medium and 0 High findings.
