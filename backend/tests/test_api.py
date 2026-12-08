import os
import tempfile
import unittest
import uuid

TEST_DIR = tempfile.mkdtemp(prefix="vorqen_tests_")
os.environ["VORQEN_DB_PATH"] = os.path.join(TEST_DIR, "test.db")

from backend.app.main import app
from backend.tests.csrf_client import CsrfTestClient
app.test_client_class = CsrfTestClient


class VORQENAPITests(unittest.TestCase):

    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

        self.email = f"test_{uuid.uuid4().hex}@example.com"

        response = self.client.post(
            "/api/auth/register",
            json={
                "organization": "VORQEN Test Organization",
                "email": self.email,
                "password": "TestPassword123!"
            }
        )

        self.assertEqual(response.status_code, 201)

        login = self.client.post("/api/auth/login", json={"email": self.email, "password": "TestPassword123!"})
        self.assertEqual(login.status_code, 200)

    def test_health(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["status"], "ok")

    def test_unauthenticated_access(self):
        client = app.test_client()
        response = client.get("/api/assets")
        self.assertEqual(response.status_code, 401)

    def test_create_read_update_delete_asset(self):
        response = self.client.post(
            "/api/assets",
            json={
                "name": "VORQEN Automated Test",
                "asset_type": "test",
                "status": "active"
            }
        )
        self.assertEqual(response.status_code, 201)

        asset_id = response.json["data"]["id"]

        response = self.client.get("/api/assets")
        self.assertEqual(response.status_code, 200)

        response = self.client.patch(
            f"/api/assets/{asset_id}",
            json={"status": "maintenance"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"]["status"], "maintenance")

        response = self.client.delete(
            f"/api/assets/{asset_id}"
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.delete(
            f"/api/assets/{asset_id}"
        )
        self.assertEqual(response.status_code, 404)

    def test_invalid_resource(self):
        response = self.client.get("/api/unknown")
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
