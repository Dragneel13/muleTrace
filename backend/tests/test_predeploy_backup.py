import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from cloud.predeploy_backup import backup_before_start


class PredeployBackupTests(unittest.TestCase):
    def test_online_backup_includes_wal_and_reuses_verified_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db = root / "state.sqlite"
            conn = sqlite3.connect(db)
            try:
                conn.execute("PRAGMA journal_mode=WAL")
                conn.execute("CREATE TABLE cases (id INTEGER)")
                conn.execute("INSERT INTO cases VALUES (42)")
                conn.commit()
                target = backup_before_start(db, root / "backups", "release-1")
                with closing(sqlite3.connect(target)) as saved:
                    self.assertEqual(saved.execute("SELECT id FROM cases").fetchall(), [(42,)])
                    self.assertEqual(saved.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                self.assertEqual(backup_before_start(db, root / "backups", "release-1"), target)
            finally:
                conn.close()

    def test_missing_database_and_invalid_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIsNone(backup_before_start(root / "missing", root / "backups", "release"))
            db = root / "state.sqlite"
            sqlite3.connect(db).close()
            with self.assertRaises(ValueError):
                backup_before_start(db, root / "backups", "../escape")
