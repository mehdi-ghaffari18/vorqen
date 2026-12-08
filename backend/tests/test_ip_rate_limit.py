import os
import tempfile
import unittest
import uuid

TEST_DIR = tempfile.mkdtemp(prefix="vorqen_ip_")
os.environ["VORQEN_DB_PATH"] = os.path.join(TEST_DIR, "ip.db")

from backend.app.main import app
from backend.tests.csrf_client import CsrfTestClient
app.test_client_class = CsrfTestClient


class IpRateLimitTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()
        from backend.app import ratelimit
        ratelimit._failures.clear()

    def _login(self, email):
        return self.client.post("/api/auth/login", json={"email": email, "password": "WrongPassword123!"}, environ_base={"REMOTE_ADDR": "203.0.113.7"})

    def test_many_emails_from_one_ip_return_429(self):
        from backend.app import ratelimit
        for i in range(ratelimit.IP_MAX_FAILURES):
            self._login("user" + str(i) + "_" + uuid.uuid4().hex + "@example.com")
        response = self._login("another_" + uuid.uuid4().hex + "@example.com")
        self.assertEqual(response.status_code, 429)


if __name__ == "__main__":
    unittest.main()
