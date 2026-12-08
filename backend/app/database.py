import os
import sqlite3
from contextlib import contextmanager

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.environ.get("VORQEN_DB_PATH", os.path.join(DATA_DIR, "vorqen.db"))


@contextmanager
def get_db():
    os.makedirs(os.path.dirname(os.path.abspath(DB_PATH)), exist_ok=True)

    conn = sqlite3.connect(
        DB_PATH,
        timeout=10
    )
    conn.row_factory = sqlite3.Row

    try:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 10000")

        yield conn

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS organizations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            organization_id INTEGER NOT NULL,
            email TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'analyst'
                CHECK(role IN ('admin', 'analyst', 'viewer')),
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(organization_id, email),
            UNIQUE(email),
            FOREIGN KEY(organization_id)
                REFERENCES organizations(id)
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            organization_id INTEGER,
            user_id INTEGER,
            event_type TEXT NOT NULL,
            resource_type TEXT NOT NULL DEFAULT '',
            resource_id INTEGER,
            outcome TEXT NOT NULL DEFAULT 'success'
                CHECK(outcome IN ('success', 'failure')),
            ip_address TEXT NOT NULL DEFAULT '',
            details TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(organization_id)
                REFERENCES organizations(id),
            FOREIGN KEY(user_id)
                REFERENCES users(id)
                ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            asset_type TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'unknown',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            severity TEXT NOT NULL DEFAULT 'low',
            status TEXT NOT NULL DEFAULT 'open',
            description TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            severity TEXT NOT NULL DEFAULT 'low',
            status TEXT NOT NULL DEFAULT 'open',
            description TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """)

        for table in ("assets", "alerts", "incidents"):
            columns = {
                row["name"]
                for row in conn.execute(
                    f"PRAGMA table_info({table})"
                ).fetchall()
            }

            if "organization_id" not in columns:
                conn.execute(
                    f"ALTER TABLE {table} ADD COLUMN organization_id INTEGER REFERENCES organizations(id)"
                )

        conn.executescript("""
        CREATE INDEX IF NOT EXISTS idx_audit_org_time
        ON audit_logs(organization_id, created_at);

        CREATE INDEX IF NOT EXISTS idx_audit_user_time
        ON audit_logs(user_id, created_at);

        CREATE INDEX IF NOT EXISTS idx_users_org
        ON users(organization_id);

        CREATE INDEX IF NOT EXISTS idx_assets_org
        ON assets(organization_id);

        CREATE INDEX IF NOT EXISTS idx_alerts_org
        ON alerts(organization_id);

        CREATE INDEX IF NOT EXISTS idx_incidents_org
        ON incidents(organization_id);
        """)
