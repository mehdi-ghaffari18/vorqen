import os
import tempfile
import unittest
import uuid

TEST_DIR = tempfile.mkdtemp(prefix="vorqen_rl_")
os.environ["VORQEN_DB_PATH"] = os.path.join(TEST_DIR, "rl.db")

from backend.app.main import app
from backend.tests.csrf_client import CsrfTestClient
app.test_client_class = CsrfTestClient


class RateLimitTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()
        self.email = "rl_" + uuid.uuid4().hex + "@example.com"
        self.password = "TestPassword123!"
        self.client.post("/api/auth/register", json={"organization": "RL Org", "email": self.email, "password": self.password})
        self.client.post("/api/auth/logout")

    def _login(self, password):
        return self.client.post("/api/auth/login", json={"email": self.email, "password": password})

    def test_repeated_failures_return_429(self):
        for _ in range(5):
            self.assertEqual(self._login("WrongPassword123!").status_code, 401)
        self.assertEqual(self._login("WrongPassword123!").status_code, 429)

    def test_correct_password_blocked_while_limited(self):
        for _ in range(5):
            self._login("WrongPassword123!")
        self.assertEqual(self._login(self.password).status_code, 429)


if __name__ == "__main__":
    unittest.main()
