import os
import tempfile
import unittest
import uuid

TEST_DIR = tempfile.mkdtemp(prefix="vorqen_val_")
os.environ["VORQEN_DB_PATH"] = os.path.join(TEST_DIR, "val.db")

from backend.app.main import app
from backend.tests.csrf_client import CsrfTestClient
app.test_client_class = CsrfTestClient


class ValidationTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()
        self.email = "val_" + uuid.uuid4().hex + "@example.com"
        self.client.post("/api/auth/register", json={"organization": "Val Org", "email": self.email, "password": "TestPassword123!"})
        self.client.post("/api/auth/login", json={"email": self.email, "password": "TestPassword123!"})

    def test_missing_required_field_returns_400(self):
        response = self.client.post("/api/assets", json={"name": "no type"})
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
