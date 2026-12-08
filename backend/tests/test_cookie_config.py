import os
import tempfile
import unittest

TEST_DIR = tempfile.mkdtemp(prefix="vorqen_cfg_")
os.environ["VORQEN_DB_PATH"] = os.path.join(TEST_DIR, "cfg.db")

from backend.app.main import create_app


class CookieConfigTests(unittest.TestCase):
    def tearDown(self):
        os.environ.pop("VORQEN_ENV", None)

    def test_production_cookie_is_secure(self):
        os.environ["VORQEN_ENV"] = "production"
        os.environ["VORQEN_SECRET_KEY"] = "x" * 64
        app = create_app()
        self.assertTrue(app.config["SESSION_COOKIE_SECURE"])

    def test_development_cookie_is_not_secure(self):
        os.environ["VORQEN_ENV"] = "development"
        app = create_app()
        self.assertFalse(app.config["SESSION_COOKIE_SECURE"])


if __name__ == "__main__":
    unittest.main()
