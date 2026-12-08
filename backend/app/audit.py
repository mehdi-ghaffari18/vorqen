from flask import request, session
from .database import get_db


def record_event(
    event_type,
    resource_type="",
    resource_id=None,
    outcome="success",
    organization_id=None,
    user_id=None,
    details=""
):
    if outcome not in ("success", "failure"):
        raise ValueError("Invalid audit outcome")

    if user_id is None:
        user_id = session.get("user_id")

    if organization_id is None and user_id is not None:
        with get_db() as conn:
            user = conn.execute(
                """
                SELECT organization_id
                FROM users
                WHERE id = ?
                """,
                (user_id,)
            ).fetchone()

            if user:
                organization_id = user["organization_id"]

    ip_address = request.remote_addr or ""

    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO audit_logs (
                organization_id,
                user_id,
                event_type,
                resource_type,
                resource_id,
                outcome,
                ip_address,
                details
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                organization_id,
                user_id,
                event_type,
                resource_type,
                resource_id,
                outcome,
                ip_address[:64],
                str(details)[:1000]
            )
        )
