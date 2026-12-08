import os
import tempfile
import unittest
import uuid
TEST_DIR = tempfile.mkdtemp(prefix="vorqen_roles_")
os.environ["VORQEN_DB_PATH"] = os.path.join(TEST_DIR, "roles.db")
from backend.app.main import app
from backend.tests.csrf_client import CsrfTestClient
app.test_client_class = CsrfTestClient
from backend.app.database import get_db
from backend.app.security import hash_password


class RoleTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.password = "TestPassword123!"
        self.admin_email = "admin_" + uuid.uuid4().hex + "@example.com"
        self.viewer_email = "viewer_" + uuid.uuid4().hex + "@example.com"
        self.admin = app.test_client()
        self.admin.post("/api/auth/register", json={"organization": "Roles Org", "email": self.admin_email, "password": self.password})
        with get_db() as conn:
            org_id = conn.execute("SELECT organization_id FROM users WHERE email = ?", (self.admin_email,)).fetchone()["organization_id"]
            conn.execute("INSERT INTO users (organization_id, email, password_hash, role) VALUES (?, ?, ?, 'viewer')", (org_id, self.viewer_email, hash_password(self.password)))
        self.admin.post("/api/auth/login", json={"email": self.admin_email, "password": self.password})
        created = self.admin.post("/api/assets", json={"name": "Roles asset", "asset_type": "server"})
        self.asset_id = created.get_json()["data"]["id"]
        self.viewer = app.test_client()
        self.viewer.post("/api/auth/login", json={"email": self.viewer_email, "password": self.password})

    def test_viewer_cannot_create(self):
        self.assertEqual(self.viewer.post("/api/assets", json={"name": "x", "asset_type": "server"}).status_code, 403)

    def test_viewer_cannot_edit(self):
        self.assertEqual(self.viewer.patch("/api/assets/" + str(self.asset_id), json={"name": "hacked"}).status_code, 403)

    def test_viewer_cannot_delete(self):
        self.assertEqual(self.viewer.delete("/api/assets/" + str(self.asset_id)).status_code, 403)

    def test_viewer_can_read(self):
        self.assertEqual(self.viewer.get("/api/assets").status_code, 200)

    def test_admin_can_delete_own_record(self):
        self.assertIn(self.admin.delete("/api/assets/" + str(self.asset_id)).status_code, (200, 204))


if __name__ == "__main__":
    unittest.main()
