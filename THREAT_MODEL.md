# Threat Model: VORQEN Backend

## 1. Overview
VORQEN is a secure authentication and access control backend built with Flask and SQLite. This document outlines the security assumptions, potential threats, and mitigation strategies using the STRIDE methodology.

## 2. Assets
- **User Credentials:** Passwords (hashed with Argon2id).
- **Session Data:** Stored in server-side memory/cookies.
- **Organizational Data:** Assets, alerts, and incidents scoped by organization_id.
- **Audit Logs:** Records of authentication and access events.

## 3. Trust Boundaries
- **Public Internet:** Untrusted. All inputs must be validated.
- **Flask Application:** Trusted internal logic.
- **SQLite Database:** Trusted storage, but subject to SQL injection if not parameterized.

## 4. STRIDE Analysis

| Threat Category | Description | Mitigation in VORQEN | Status |
| :--- | :--- | :--- | :--- |
| **S**poofing | Attacker pretends to be a legitimate user. | Argon2id hashing, Secure Session Cookies, CSRF Protection. | ✅ Implemented |
| **T**ampering | Modifying data in transit or storage. | Input validation (400 errors), Parameterized SQL queries, Role-based checks. | ✅ Implemented |
| **R**epudiation | User denies performing an action. | Comprehensive Audit Logging (`audit_logs` table) for all auth/access events. | ✅ Implemented |
| **I**nformation Disclosure | Leaking sensitive data (e.g., user enumeration). | Constant-time password verification, Uniform error messages for login/register. | ✅ Implemented |
| **D**enial of Service | Overwhelming the system with requests. | In-memory Rate Limiting (Email & IP), Timeout on DB connections. | ⚠️ Limited (In-memory) |
| **E**levation of Privilege | Gaining admin rights without authorization. | Strict Role-Based Access Control (RBAC) in `routes.py`, Tenant Isolation. | ✅ Implemented |

## 5. Known Limitations & Future Work
- **Rate Limiting:** Currently in-memory; resets on restart. Future: Use Redis.
- **Transport Security:** Relies on external HTTPS/WAF. Future: HSTS headers.
- **Concurrency:** Registration uses DB constraints to prevent race conditions.

## 6. Conclusion
VORQEN prioritizes defense-in-depth. While not production-ready, it demonstrates robust security principles suitable for educational and prototyping purposes.
