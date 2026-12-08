import os
import tempfile
import unittest
from unittest import mock
import uuid

TEST_DIR = tempfile.mkdtemp(prefix="vorqen_timing_")
os.environ["VORQEN_DB_PATH"] = os.path.join(TEST_DIR, "timing.db")

from backend.app.main import app
from backend.app import auth as auth_module
from backend.tests.csrf_client import CsrfTestClient


class LoginTimingTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = CsrfTestClient(app, app.response_class)

    def test_unknown_email_still_runs_password_check(self):
        with mock.patch.object(auth_module, "verify_password", return_value=False) as spy:
            self.client.post("/api/auth/login", json={"email": "nobody_" + uuid.uuid4().hex + "@example.com", "password": "WrongPassword123!"})
        self.assertTrue(spy.called)


if __name__ == "__main__":
    unittest.main()
