# Technical Write-up: VORQEN Backend Architecture

## Executive Summary
VORQEN is a security-focused authentication backend demonstrating defense-in-depth principles. This document explains the architectural decisions, security trade-offs, and implementation challenges encountered during development.

## 1. Architecture Overview
VORQEN follows a layered architecture:
- **Routes Layer** (`routes.py`, `auth.py`): HTTP request handling, input validation
- **Models Layer** (`models.py`): Data access with parameterized queries
- **Security Layer** (`security.py`): Cryptographic operations (Argon2id, Scrypt)
- **Database Layer** (`database.py`): Transaction management with SQLite

## 2. Key Design Decisions

### 2.1 Why Argon2id with ctypes?
**Decision:** Implement Argon2id hashing using `ctypes` to call `libargon2` directly.

**Rationale:**
- Argon2id is the current OWASP-recommended algorithm for password hashing.
- Using `ctypes` allowed development on Termux (Android) without requiring a full C compiler toolchain.
- Direct library calls provide better control over memory allocation and error handling.

**Trade-off:** Increased complexity compared to using `argon2-cffi`, but demonstrates low-level systems programming skills.

### 2.2 Why In-Memory Rate Limiting?
**Decision:** Store rate-limit counters in Python dictionaries with thread-safe locks.

**Rationale:**
- Simplicity: No external dependencies (Redis, Memcached).
- Suitable for single-process deployments.
- Fast lookups with O(1) complexity.

**Trade-off:** State is lost on restart. Production deployments require shared storage (Redis).

### 2.3 Why Constant-Time Verification?
**Decision:** Always perform password hashing even for unknown emails during login.

**Rationale:**
- Prevents user enumeration attacks via timing side-channels.
- Attackers cannot determine if an email exists by measuring response time.

**Implementation:** Use `_DUMMY_HASH` for non-existent users, ensuring identical computational cost.

## 3. Security Challenges & Solutions

### 3.1 Race Condition in Registration
**Problem:** Two concurrent requests with the same email could both pass the `SELECT` check and create duplicate accounts.

**Solution:**
1. Added `UNIQUE(email)` constraint at the database level.
2. Wrapped registration logic in `try-except IntegrityError`.
3. Return uniform 201 response to prevent enumeration.

**Result:** Database enforces consistency even under concurrent access.

### 3.2 SQL Injection Prevention
**Problem:** Dynamic table names in `models.py` could be exploited if not validated.

**Solution:**
- Allow-list validation (`ALLOWED_FIELDS`) before query construction.
- All user inputs passed as query parameters (`?` placeholders).
- Bandit static analysis confirms no SQL injection vulnerabilities.

### 3.3 CSRF Protection
**Problem:** Cross-site request forgery could allow attackers to perform actions on behalf of authenticated users.

**Solution:**
- Generate per-session CSRF tokens.
- Require `X-CSRF-Token` header for all state-changing requests.
- Use `hmac.compare_digest` for constant-time token comparison.

## 4. Testing Strategy
- **48 unit/integration tests** covering authentication, authorization, and data isolation.
- **Security tests:** Timing attack resistance, CSRF validation, rate limiting.
- **Edge cases:** Invalid inputs, concurrent registrations, inactive users.

## 5. Limitations & Future Work
1. **Rate Limiting:** Migrate to Redis for distributed deployments.
2. **Transport Security:** Add HSTS headers and enforce HTTPS.
3. **Multi-Factor Authentication:** Implement TOTP-based 2FA.
4. **Performance:** Optimize Argon2id parameters for production workloads.

## 6. Conclusion
VORQEN demonstrates that security is not an afterthought but a core architectural principle. By prioritizing defense-in-depth, input validation, and cryptographic best practices, the system provides a robust foundation for secure authentication workflows.

---

**Author:** Mehdi Ghaffari  
**Date:** December 2026  
**Status:** Educational prototype (not production-ready)
