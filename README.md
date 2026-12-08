# VORQEN Backend

VORQEN is an early-stage backend for secure authentication and organization-scoped data access, built with Flask and SQLite.

## Status

This is a prototype under active development. It is not yet production-ready. See SECURITY.md for the verified controls and known limitations.

## What works today

- Registration and login with Argon2id password hashing and automatic upgrade of legacy Scrypt hashes.
- Login rate limiting by email and by IP.
- CSRF protection for state-changing requests.
- Organization-scoped data for assets, alerts, and incidents, with role-based access.
- Audit events for authentication and access decisions.

## What is planned, not built

The architecture document lists many modules (threat radar, evidence vault, digital twin, and others). None of them are implemented yet.

## Running the tests

    python -m unittest discover -s backend/tests -p "test_*.py"

The full suite currently has 47 tests and passes. Argon2id hashing makes the suite slow on low-power devices.

## Configuration

- VORQEN_ENV=production enables the Secure cookie flag and requires VORQEN_SECRET_KEY (64 or more characters).
- VORQEN_DB_PATH sets the database file location.

## Security

See SECURITY.md. Do not report vulnerabilities in public issues.

## License

Not yet chosen. Add a LICENSE file before public release.
