import base64
import hashlib
import os
import sqlite3
import tempfile
import unittest
import uuid

TEST_DIR = tempfile.mkdtemp(prefix="vorqen_rehash_")
os.environ["VORQEN_DB_PATH"] = os.path.join(TEST_DIR, "rehash.db")

from backend.app.main import app
from backend.tests.csrf_client import CsrfTestClient
app.test_client_class = CsrfTestClient
from backend.app.database import get_db, init_db


def legacy_scrypt(password):
    salt = os.urandom(16)
    key = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return "scrypt$16384$8$1$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(key).decode()


class RehashOnLoginHTTPTests(unittest.TestCase):

    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()
        self.password = "LegacyPassword123!"
        self.email = f"legacy_{uuid.uuid4().hex}@example.com"

        with get_db() as conn:
            cursor = conn.execute("INSERT INTO organizations (name) VALUES (?)", ("Legacy Org",))
            org_id = cursor.lastrowid
            conn.execute(
                "INSERT INTO users (organization_id, email, password_hash, role) VALUES (?, ?, ?, 'admin')",
                (org_id, self.email, legacy_scrypt(self.password)),
            )

    def test_login_upgrades_scrypt_hash_to_argon2id(self):
        response = self.client.post(
            "/api/auth/login",
            json={"email": self.email, "password": self.password},
        )
        self.assertEqual(response.status_code, 200)

        with get_db() as conn:
            row = conn.execute(
                "SELECT password_hash FROM users WHERE email = ?", (self.email,)
            ).fetchone()

        self.assertTrue(row["password_hash"].startswith("$argon2id$"))

    def test_login_still_works_after_upgrade(self):
        self.client.post("/api/auth/login", json={"email": self.email, "password": self.password})
        self.client.post("/api/auth/logout")
        response = self.client.post(
            "/api/auth/login",
            json={"email": self.email, "password": self.password},
        )
        self.assertEqual(response.status_code, 200)



    def test_wrong_password_rejected_after_upgrade(self):
        self.client.post("/api/auth/login", json={"email": self.email, "password": self.password})
        self.client.post("/api/auth/logout")
        response = self.client.post(
            "/api/auth/login",
            json={"email": self.email, "password": "WrongPassword123!"},
        )
        self.assertEqual(response.status_code, 401)

        with get_db() as conn:
            row = conn.execute(
                "SELECT password_hash FROM users WHERE email = ?", (self.email,)
            ).fetchone()
        self.assertTrue(row["password_hash"].startswith("$argon2id$"))


if __name__ == "__main__":
    unittest.main()
