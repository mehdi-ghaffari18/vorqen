import os
import shutil
import sqlite3
import tempfile
import unittest

TEST_DIR = tempfile.mkdtemp(prefix="vorqen_backup_")
DB = os.path.join(TEST_DIR, "live.db")
BACKUP = os.path.join(TEST_DIR, "live.backup.db")
os.environ["VORQEN_DB_PATH"] = DB

from backend.app.database import init_db, get_db


class BackupRestoreTests(unittest.TestCase):
    def setUp(self):
        init_db()
        with get_db() as conn:
            conn.execute("INSERT INTO organizations (name) VALUES (?)", ("Backup Org",))

    def test_backup_then_restore_keeps_data(self):
        src = sqlite3.connect(DB)
        dst = sqlite3.connect(BACKUP)
        src.backup(dst)
        dst.close()
        src.close()
        os.remove(DB)
        shutil.copy(BACKUP, DB)
        with get_db() as conn:
            row = conn.execute("SELECT name FROM organizations WHERE name = ?", ("Backup Org",)).fetchone()
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        self.assertIsNotNone(row)
        self.assertEqual(integrity, "ok")


if __name__ == "__main__":
    unittest.main()
