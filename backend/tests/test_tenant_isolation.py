import os
import tempfile
import unittest
import uuid

TEST_DIR = tempfile.mkdtemp(prefix="vorqen_tenant_")
os.environ["VORQEN_DB_PATH"] = os.path.join(TEST_DIR, "tenant.db")

from backend.app.main import app
from backend.tests.csrf_client import CsrfTestClient
app.test_client_class = CsrfTestClient


def register_and_login(client, org_name):
    email = f"{uuid.uuid4().hex}@example.com"
    password = "TestPassword123!"
    client.post("/api/auth/register", json={
        "organization": org_name, "email": email, "password": password,
    })
    client.post("/api/auth/logout")
    client.post("/api/auth/login", json={"email": email, "password": password})
    return client


class TenantIsolationTests(unittest.TestCase):

    def setUp(self):
        app.config["TESTING"] = True
        self.a = register_and_login(app.test_client(), "Org A")
        self.b = register_and_login(app.test_client(), "Org B")
        created = self.b.post("/api/assets", json={"name": "B secret asset", "asset_type": "server"})
        self.b_asset_id = created.get_json()["data"]["id"]

    def test_list_does_not_show_other_org(self):
        response = self.a.get("/api/assets")
        names = [r["name"] for r in response.get_json()["data"]]
        self.assertNotIn("B secret asset", names)

    def test_patch_other_org_record_is_not_found(self):
        response = self.a.patch(f"/api/assets/{self.b_asset_id}", json={"name": "hacked"})
        self.assertEqual(response.status_code, 404)

    def test_post_cannot_set_other_organization(self):
        response = self.a.post("/api/assets", json={"name": "A asset", "asset_type": "server", "organization_id": 999})
        self.assertEqual(response.status_code, 201)
        self.assertNotEqual(response.get_json()["data"]["organization_id"], 999)

    def test_delete_other_org_record_does_not_remove_it(self):
        self.a.delete(f"/api/assets/{self.b_asset_id}")
        response = self.b.get("/api/assets")
        names = [r["name"] for r in response.get_json()["data"]]
        self.assertIn("B secret asset", names)


if __name__ == "__main__":
    unittest.main()
