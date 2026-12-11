"""Exercise retry, restart, rollback and concurrent delivery in a temporary database."""

import importlib.util
import sqlite3
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "seats.sqlite"
        with closing(sqlite3.connect(self.path)) as conn:
            conn.executescript("""
                CREATE TABLE stock(id INTEGER PRIMARY KEY, remaining INTEGER NOT NULL CHECK(remaining >= 0));
                INSERT INTO stock VALUES (1, 5);
                CREATE TABLE receipt(request_id TEXT PRIMARY KEY, quantity INTEGER NOT NULL,
                                     decision TEXT NOT NULL, remaining INTEGER NOT NULL);
            """)

    def deliver(self, request_id, quantity):
        with closing(sqlite3.connect(self.path, timeout=5)) as conn:
            return candidate.reserve(conn, request_id, quantity)

    def state(self):
        with closing(sqlite3.connect(self.path)) as conn:
            return conn.execute("SELECT remaining, (SELECT count(*) FROM receipt) FROM stock").fetchone()

    def test_lost_reply_restart_and_original_receipt(self):
        self.deliver("R", 3)  # The caller discards the reply after the commit.
        self.assertEqual(self.deliver("S", 1), ("accepted", 1))
        self.assertEqual(self.deliver("R", 3), ("accepted", 2))
        self.assertEqual(self.state(), (1, 2))

    def test_refusal_and_conflicting_reuse(self):
        self.assertEqual(self.deliver("R", 6), ("refused", 5))
        self.assertEqual(self.deliver("S", 2), ("accepted", 3))
        self.assertEqual(self.deliver("R", 6), ("refused", 5))
        with self.assertRaises(ValueError):
            self.deliver("R", 1)
        self.assertEqual(self.state(), (3, 2))

    def test_concurrent_duplicate(self):
        ready = Barrier(2)
        def submit():
            ready.wait(timeout=5)
            return self.deliver("same", 4)
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(submit) for _ in range(2)]
            self.assertEqual([f.result(timeout=10) for f in futures], [("accepted", 1)] * 2)
        self.assertEqual(self.state(), (1, 1))

    def test_abort_during_receipt_write(self):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute("""CREATE TRIGGER stop BEFORE INSERT ON receipt BEGIN
                            SELECT RAISE(ABORT, 'receipt unavailable'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.deliver("R", 3)
        self.assertEqual(self.state(), (5, 0))


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    source = Path(sys.argv.pop(1))
    spec = importlib.util.spec_from_file_location("candidate", source)
    candidate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(candidate)
    unittest.main(verbosity=2)
