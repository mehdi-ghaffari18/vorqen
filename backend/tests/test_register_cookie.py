import os
import tempfile
import unittest
import uuid

TEST_DIR = tempfile.mkdtemp(prefix="vorqen_cookie_")
os.environ["VORQEN_DB_PATH"] = os.path.join(TEST_DIR, "cookie.db")

from backend.app.main import app
from backend.tests.csrf_client import CsrfTestClient
app.test_client_class = CsrfTestClient


class RegisterCookieTests(unittest.TestCase):

    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_register_sets_no_session_cookie(self):
        response = self.client.post("/api/auth/register", json={
            "organization": "Cookie Org",
            "email": f"cookie_{uuid.uuid4().hex}@example.com",
            "password": "TestPassword123!",
        })
        self.assertEqual(response.status_code, 201)
        self.assertIsNone(response.headers.get("Set-Cookie"))


if __name__ == "__main__":
    unittest.main()
