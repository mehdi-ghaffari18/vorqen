import re
from flask import Blueprint, jsonify, request, session
from .database import get_db
from sqlite3 import IntegrityError
from .security import hash_password, verify_password, needs_rehash
from .audit import record_event

_DUMMY_HASH = hash_password("dummy-timing-password-xxxxxxxx")
from .ratelimit import is_limited, is_ip_limited, record_failure, record_ip_failure, reset

auth = Blueprint("auth", __name__)


def valid_email(email):
    if not isinstance(email, str) or len(email) > 254:
        return False
    return re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) is not None


def public_user(user):
    return {
        "id": user["id"],
        "email": user["email"],
        "organization_id": user["organization_id"],
        "role": user["role"]
    }


@auth.post("/register")
def register():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A JSON object is required"}), 400

    organization = data.get("organization")
    email = data.get("email")
    password = data.get("password")

    if not isinstance(organization, str) or not organization.strip():
        return jsonify({"error": "Organization name is required"}), 400

    organization = organization.strip()

    if len(organization) > 120:
        return jsonify({"error": "Organization name is too long"}), 400

    if not valid_email(email):
        return jsonify({"error": "A valid email is required"}), 400

    email = email.strip().lower()

    if not isinstance(password, str) or not 12 <= len(password) <= 1024:
        return jsonify({
            "error": "Password must contain 12 to 1024 characters"
        }), 400

    try:
        password_hash = hash_password(password)
    except ValueError:
        return jsonify({"error": "Invalid password"}), 400

    try:
     with get_db() as conn:
       existing = conn.execute(
           "SELECT id FROM users WHERE email = ?",
           (email,)
       ).fetchone()
       if existing:
           return jsonify({"message": "Registration received"}), 201
       cursor = conn.execute(
           "INSERT INTO organizations (name) VALUES (?)",
           (organization,)
       )
       organization_id = cursor.lastrowid
       cursor = conn.execute(
           """
           INSERT INTO users
           (organization_id, email, password_hash, role)
           VALUES (?, ?, ?, 'admin')
           """,
           (organization_id, email, password_hash)
       )
       user_id = cursor.lastrowid
       user = conn.execute(
           """
           SELECT id, email, organization_id, role
           FROM users WHERE id = ?
           """,
           (user_id,)
       ).fetchone()
       result = public_user(user)
    except IntegrityError:
        return jsonify({"message": "Registration received"}), 201

    record_event(
        "auth.register",
        resource_type="user",
        resource_id=result["id"],
        organization_id=result["organization_id"],
        user_id=result["id"]
    )

    return jsonify({"message": "Registration received"}), 201


@auth.post("/login")
def login():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A JSON object is required"}), 400

    email = data.get("email")
    password = data.get("password")

    if not valid_email(email) or not isinstance(password, str):
        record_event("auth.login", outcome="failure", details="invalid_credentials")
        return jsonify({"error": "Invalid email or password"}), 401

    email = email.strip().lower()

    ip = request.remote_addr or "unknown"
    if is_ip_limited(ip) or is_limited(email):
        return jsonify({"error": "Too many failed attempts"}), 429

    with get_db() as conn:
        user = conn.execute(
            """
            SELECT id, email, password_hash, organization_id, role
            FROM users
            WHERE email = ? AND is_active = 1
            """,
            (email,)
        ).fetchone()

    stored = user["password_hash"] if user else _DUMMY_HASH
    password_ok = verify_password(password, stored)
    if user is None or not password_ok:
        record_event(
            "auth.login",
            resource_type="user",
            resource_id=user["id"] if user else None,
            organization_id=user["organization_id"] if user else None,
            user_id=user["id"] if user else None,
            outcome="failure",
            details="invalid_credentials"
        )
        record_failure(email)
        record_ip_failure(ip)
        return jsonify({"error": "Invalid email or password"}), 401

    if needs_rehash(user["password_hash"]):
        upgraded_hash = hash_password(password)
        with get_db() as conn:
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (upgraded_hash, user["id"]),
            )

    record_event(
        "auth.login",
        resource_type="user",
        resource_id=user["id"],
        organization_id=user["organization_id"],
        user_id=user["id"]
    )

    reset(email)

    session.clear()
    session["user_id"] = user["id"]
    session["organization_id"] = user["organization_id"]

    return jsonify({"data": public_user(user)})


@auth.post("/logout")
def logout():
    user_id = session.get("user_id")
    organization_id = session.get("organization_id")

    if user_id:
        record_event(
            "auth.logout",
            resource_type="user",
            resource_id=user_id,
            organization_id=organization_id,
            user_id=user_id
        )

    session.clear()
    return jsonify({"message": "Logged out"})


@auth.get("/me")
def me():
    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"error": "Authentication required"}), 401

    with get_db() as conn:
        user = conn.execute(
            """
            SELECT id, email, organization_id, role
            FROM users
            WHERE id = ? AND is_active = 1
            """,
            (user_id,)
        ).fetchone()

    if user is None:
        session.clear()
        return jsonify({"error": "Authentication required"}), 401

    return jsonify({"data": public_user(user)})
