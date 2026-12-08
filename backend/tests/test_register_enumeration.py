import os
import tempfile
import unittest
import uuid

TEST_DIR = tempfile.mkdtemp(prefix="vorqen_enum_")
os.environ["VORQEN_DB_PATH"] = os.path.join(TEST_DIR, "enum.db")

from backend.app.main import app
from backend.tests.csrf_client import CsrfTestClient
app.test_client_class = CsrfTestClient


class RegisterEnumerationTests(unittest.TestCase):

    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_duplicate_and_new_email_get_same_response(self):
        email = f"dup_{uuid.uuid4().hex}@example.com"
        payload = {
            "organization": "Enum Org",
            "email": email,
            "password": "TestPassword123!",
        }
        first = self.client.post("/api/auth/register", json=payload)
        self.client.post("/api/auth/logout")
        second = self.client.post("/api/auth/register", json={**payload, "organization": "Other Org"})

        self.assertEqual(first.status_code, second.status_code)
        self.assertEqual(first.get_json().keys(), second.get_json().keys())


if __name__ == "__main__":
    unittest.main()
