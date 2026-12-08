import os
import tempfile
import unittest
import uuid

TEST_DIR = tempfile.mkdtemp(prefix="vorqen_me_")
os.environ["VORQEN_DB_PATH"] = os.path.join(TEST_DIR, "me.db")

from backend.app.main import app
from backend.app.database import get_db
from backend.tests.csrf_client import CsrfTestClient


class MeSessionTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.email = "me_" + uuid.uuid4().hex + "@example.com"
        self.password = "TestPassword123!"
        self.client = CsrfTestClient(app, app.response_class)
        self.client.post("/api/auth/register", json={"organization": "Me Org", "email": self.email, "password": self.password})
        self.client.post("/api/auth/login", json={"email": self.email, "password": self.password})

    def test_me_after_logout_returns_401(self):
        self.client.post("/api/auth/logout")
        response = self.client.get("/api/auth/me")
        self.assertEqual(response.status_code, 401)

    def test_inactive_user_cannot_login(self):
        with get_db() as conn:
            conn.execute("UPDATE users SET is_active = 0 WHERE email = ?", (self.email,))
        fresh = CsrfTestClient(app, app.response_class)
        response = fresh.post("/api/auth/login", json={"email": self.email, "password": self.password})
        self.assertEqual(response.status_code, 401)

    def test_deactivated_session_loses_access(self):
        with get_db() as conn:
            conn.execute("UPDATE users SET is_active = 0 WHERE email = ?", (self.email,))
        response = self.client.get("/api/auth/me")
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
