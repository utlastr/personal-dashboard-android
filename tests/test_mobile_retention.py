"""Isolated retention tests: never touch the real usage database."""
import importlib.util
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest

spec = importlib.util.spec_from_file_location("mobile", Path(__file__).parents[1] / "tools/mobile_service.py")
mobile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mobile)


class RetentionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old = mobile.STATE, mobile.DB, mobile.TOKEN_PATH
        mobile.STATE = Path(self.temp.name)
        mobile.DB = mobile.STATE / "mobile.sqlite3"
        mobile.TOKEN_PATH = mobile.STATE / "token"
        mobile.init_db()
        self.start = int(time.time()*1000)-600000

    def tearDown(self):
        mobile.STATE, mobile.DB, mobile.TOKEN_PATH = self.old
        self.temp.cleanup()

    def payload(self, identity, start, end):
        return {"device":"android-test","name":"Test","role":"personal","sessions":[{
            "id":identity,"start":start,"end":end,"pkg":"test.app","app":"Test App",
            "purpose":"personal"}]}

    def test_reinstall_overlap_and_retry(self):
        a=self.start
        mobile.accept(self.payload("original",a,a+60000))
        mobile.accept(self.payload("original",a,a+60000))
        mobile.accept(self.payload("reinstall",a+30000,a+90000))
        mobile.accept(self.payload("reinstall",a+30000,a+90000))
        with mobile.database() as db:
            self.assertEqual(db.execute("SELECT SUM(end-start) FROM sessions").fetchone()[0],90000)
        mobile.init_db()
        with mobile.database() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM sessions").fetchone()[0],2)

    def test_snapshot_is_independent_and_preserves_history(self):
        a=self.start
        mobile.accept(self.payload("old",a,a+60000))
        mobile.backup_database()
        snapshot=next((mobile.STATE/"backups").glob("*.sqlite3"))
        with sqlite3.connect(snapshot) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0],"ok")
            self.assertEqual(db.execute("SELECT COUNT(*) FROM sessions").fetchone()[0],1)

    def test_history_is_device_scoped_and_paginated(self):
        mobile.accept(self.payload("old",self.start,self.start+60000))
        page=mobile.history("android-test",0)
        self.assertEqual(len(page["sessions"]),1)
        self.assertEqual(mobile.history("android-test",page["cursor"])["sessions"],[])
        self.assertEqual(mobile.history("other-device",0)["sessions"],[])


if __name__ == "__main__":
    unittest.main()
