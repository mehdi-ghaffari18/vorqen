import os
import sqlite3
import tempfile
import unittest
import uuid
from contextlib import contextmanager
from unittest import mock

TEST_DIR = tempfile.mkdtemp(prefix="vorqen_tx_")
os.environ["VORQEN_DB_PATH"] = os.path.join(TEST_DIR, "tx.db")

from backend.app.main import app
from backend.app import auth as auth_module

REAL_GET_DB = auth_module.get_db


class FailingUserConn:
    def __init__(self, conn):
        self._conn = conn

    def execute(self, sql, *args, **kwargs):
        if "INSERT INTO users" in sql:
            raise sqlite3.IntegrityError("forced failure")
        return self._conn.execute(sql, *args, **kwargs)


@contextmanager
def failing_get_db():
    with REAL_GET_DB() as conn:
        yield FailingUserConn(conn)


class RegisterTransactionTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        from backend.tests.csrf_client import CsrfTestClient
        self.client = CsrfTestClient(app, app.response_class)

    def test_failed_user_insert_does_not_leave_orphan_org(self):
        org_name = "Orphan " + uuid.uuid4().hex
        with mock.patch.object(auth_module, "get_db", failing_get_db):
            try:
                self.client.post("/api/auth/register", json={"organization": org_name, "email": uuid.uuid4().hex + "@example.com", "password": "TestPassword123!"})
            except Exception:
                pass
        with REAL_GET_DB() as conn:
            row = conn.execute("SELECT id FROM organizations WHERE name = ?", (org_name,)).fetchone()
        self.assertIsNone(row)

    def test_control_successful_register_creates_org(self):
        org_name = "Control " + uuid.uuid4().hex
        self.client.post("/api/auth/register", json={"organization": org_name, "email": uuid.uuid4().hex + "@example.com", "password": "TestPassword123!"})
        with REAL_GET_DB() as conn:
            row = conn.execute("SELECT id FROM organizations WHERE name = ?", (org_name,)).fetchone()
        self.assertIsNotNone(row)


if __name__ == "__main__":
    unittest.main()
