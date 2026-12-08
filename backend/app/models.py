from .database import get_db

ALLOWED_FIELDS = {
    "assets": ["name", "asset_type", "status"],
    "alerts": ["title", "severity", "status", "description"],
    "incidents": ["title", "severity", "status", "description"]
}

def _safe_table(table):
    if table not in ALLOWED_FIELDS:
        raise ValueError("Invalid table")
    return table


def get_all(table, organization_id):
    table = _safe_table(table)
    if table not in ALLOWED_FIELDS:
        raise ValueError("Invalid table")

    with get_db() as conn:
        rows = conn.execute(
            f"SELECT * FROM {table} WHERE organization_id = ? ORDER BY id DESC",  # nosec B608
            (organization_id,)
        ).fetchall()

        return [dict(row) for row in rows]


def create_record(table, data, organization_id):
    table = _safe_table(table)
    if table not in ALLOWED_FIELDS:
        raise ValueError("Invalid table")

    fields = ALLOWED_FIELDS[table]
    required = "name" if table == "assets" else "title"

    if not isinstance(data.get(required), str) or not data[required].strip():
        raise ValueError(f"{required} is required")

    selected = [field for field in fields if field in data]
    values = [data[field] for field in selected]

    columns = ["organization_id"] + selected
    values = [organization_id] + values

    with get_db() as conn:
        cursor = conn.execute(
            f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(['?'] * len(columns))})",  # nosec B608
            values
        )

        row = conn.execute(
            f"SELECT * FROM {table} WHERE id = ? AND organization_id = ?",  # nosec B608
            (cursor.lastrowid, organization_id)
        ).fetchone()

        return dict(row)


def update_record(table, record_id, data, organization_id):
    table = _safe_table(table)
    if table not in ALLOWED_FIELDS:
        raise ValueError("Invalid table")

    fields = [field for field in ALLOWED_FIELDS[table] if field in data]

    if not fields:
        raise ValueError("No valid fields provided")

    assignments = ", ".join(f"{field} = ?" for field in fields)
    values = [data[field] for field in fields]

    with get_db() as conn:
        conn.execute(
            f"UPDATE {table} SET {assignments} WHERE id = ? AND organization_id = ?",  # nosec B608
            values + [record_id, organization_id]
        )

        row = conn.execute(
            f"SELECT * FROM {table} WHERE id = ? AND organization_id = ?",  # nosec B608
            (record_id, organization_id)
        ).fetchone()

        return dict(row) if row else None


def delete_record(table, record_id, organization_id):
    table = _safe_table(table)
    if table not in ALLOWED_FIELDS:
        raise ValueError("Invalid table")

    with get_db() as conn:
        cursor = conn.execute(
            f"DELETE FROM {table} WHERE id = ? AND organization_id = ?",  # nosec B608
            (record_id, organization_id)
        )

        return cursor.rowcount > 0
