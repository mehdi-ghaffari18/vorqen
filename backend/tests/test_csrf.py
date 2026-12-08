import os
import tempfile
import unittest
import uuid

TEST_DIR = tempfile.mkdtemp(prefix="vorqen_csrf_")
os.environ["VORQEN_DB_PATH"] = os.path.join(TEST_DIR, "csrf.db")

from flask.testing import FlaskClient
from backend.app.main import app


class CsrfTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = FlaskClient(app, app.response_class)
        self.email = "csrf_" + uuid.uuid4().hex + "@example.com"
        self.password = "TestPassword123!"
        self.token = self.client.get("/api/auth/csrf").get_json()["csrf_token"]
        self.client.post("/api/auth/register", json={"organization": "CSRF Org", "email": self.email, "password": self.password}, headers={"X-CSRF-Token": self.token})
        self.client.post("/api/auth/login", json={"email": self.email, "password": self.password}, headers={"X-CSRF-Token": self.token})
        self.token = self.client.get("/api/auth/csrf").get_json()["csrf_token"]

    def test_post_with_valid_token_succeeds(self):
        response = self.client.post("/api/assets", json={"name": "ok", "asset_type": "server"}, headers={"X-CSRF-Token": self.token})
        self.assertEqual(response.status_code, 201)

    def test_post_without_token_is_rejected(self):
        response = self.client.post("/api/assets", json={"name": "no", "asset_type": "server"})
        self.assertEqual(response.status_code, 403)

    def test_post_with_wrong_token_is_rejected(self):
        response = self.client.post("/api/assets", json={"name": "bad", "asset_type": "server"}, headers={"X-CSRF-Token": "wrong"})
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
