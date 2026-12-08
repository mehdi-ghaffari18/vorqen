import sqlite3
from functools import wraps
from flask import Blueprint, jsonify, request, session
from .database import get_db
from .models import get_all, create_record, update_record, delete_record
from .audit import record_event

api = Blueprint("api", __name__)

TABLES = ("assets", "alerts", "incidents")


def current_user():
    user_id = session.get("user_id")

    if not user_id:
        return None

    with get_db() as conn:
        user = conn.execute(
            """
            SELECT id, organization_id, role
            FROM users
            WHERE id = ? AND is_active = 1
            """,
            (user_id,)
        ).fetchone()

    return dict(user) if user else None


def require_roles(*allowed_roles):
    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            user = current_user()

            if user is None:
                record_event(
                    "access.denied",
                    outcome="failure",
                    details="authentication_required"
                )
                return jsonify({"error": "Authentication required"}), 401

            if user["role"] not in allowed_roles:
                record_event(
                    "access.denied",
                    resource_type="api",
                    organization_id=user["organization_id"],
                    user_id=user["id"],
                    outcome="failure",
                    details="insufficient_role"
                )
                return jsonify({"error": "Permission denied"}), 403

            return function(*args, **kwargs)

        return wrapper
    return decorator


def valid_table(table):
    return table in TABLES


@api.get("/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "VORQEN API",
        "mode": "prototype"
    })


@api.get("/<table>")
@require_roles("admin", "analyst", "viewer")
def list_records(table):
    if not valid_table(table):
        return jsonify({"error": "Resource not found"}), 404

    user = current_user()
    records = get_all(table, user["organization_id"])

    return jsonify({
        "data": records,
        "count": len(records)
    })


@api.post("/<table>")
@require_roles("admin", "analyst")
def add_record(table):
    if not valid_table(table):
        return jsonify({"error": "Resource not found"}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A JSON object is required"}), 400

    user = current_user()

    try:
        record = create_record(
            table,
            data,
            user["organization_id"]
        )
        return jsonify({"data": record}), 201

    except (ValueError, sqlite3.IntegrityError) as error:
        return jsonify({"error": "Invalid or missing fields"}), 400


@api.patch("/<table>/<int:record_id>")
@require_roles("admin", "analyst")
def edit_record(table, record_id):
    if not valid_table(table):
        return jsonify({"error": "Resource not found"}), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "A JSON object is required"}), 400

    user = current_user()

    try:
        record = update_record(
            table,
            record_id,
            data,
            user["organization_id"]
        )

        if record is None:
            return jsonify({"error": "Record not found"}), 404

        return jsonify({"data": record})

    except ValueError as error:
        return jsonify({"error": str(error)}), 400


@api.delete("/<table>/<int:record_id>")
@require_roles("admin")
def remove_record(table, record_id):
    if not valid_table(table):
        return jsonify({"error": "Resource not found"}), 404

    user = current_user()

    if not delete_record(
        table,
        record_id,
        user["organization_id"]
    ):
        return jsonify({"error": "Record not found"}), 404

    return jsonify({"message": "Record deleted"})
