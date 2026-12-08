import os
import tempfile
import unittest

TEST_DIR = tempfile.mkdtemp(prefix="vorqen_key_")
os.environ["VORQEN_DB_PATH"] = os.path.join(TEST_DIR, "key.db")

from backend.app import main


class SecretKeyTests(unittest.TestCase):
    def tearDown(self):
        os.environ.pop("VORQEN_ENV", None)
        os.environ.pop("VORQEN_SECRET_KEY", None)

    def test_production_without_env_key_fails(self):
        os.environ["VORQEN_ENV"] = "production"
        os.environ.pop("VORQEN_SECRET_KEY", None)
        with self.assertRaises(RuntimeError):
            main.load_session_secret()

    def test_production_uses_env_key(self):
        os.environ["VORQEN_ENV"] = "production"
        os.environ["VORQEN_SECRET_KEY"] = "x" * 64
        self.assertEqual(main.load_session_secret(), "x" * 64)


if __name__ == "__main__":
    unittest.main()
