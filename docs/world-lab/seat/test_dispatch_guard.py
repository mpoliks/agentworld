"""Disposable synthetic records only."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from threading import Barrier
import unittest

from dispatch_guard import Blocked, complete, initialize, reserve, verify


class Interlock(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "fixture.sqlite"
        initialize(self.path)

    def test_interrupted(self):
        code = ("import os,sys,dispatch_guard as g; "
                "g.reserve(sys.argv[1],b'seat',b'one'); os._exit(17)")
        child = subprocess.run([sys.executable, "-B", "-c", code, str(self.path)],
                               cwd=Path(__file__).parent, check=False)
        self.assertEqual(child.returncode, 17)
        for slot in (b"seat", b"other"):
            with self.assertRaises(Blocked):
                reserve(self.path, slot, b"one")
        with self.assertRaises(Blocked):
            complete(self.path, b"seat", b"changed", b"answer")
        with self.assertRaises(FileExistsError):
            initialize(self.path)

    def test_race(self):
        barrier = Barrier(4)
        def attempt(_):
            barrier.wait(timeout=5)
            try:
                reserve(self.path, b"seat", b"one")
                return True
            except Blocked:
                return False
        with ThreadPoolExecutor(4) as pool:
            self.assertEqual(sum(pool.map(attempt, range(4))), 1)

    def test_receipt(self):
        reserve(self.path, b"seat", b"one")
        complete(self.path, b"seat", b"one", b"answer")
        verify(self.path, b"seat", b"one", b"answer")
        for fn, args in [(reserve, (b"one",)), (reserve, (b"changed",)),
                         (complete, (b"one", b"answer")), (verify, (b"one", b"wrong")),
                         (verify, (b"changed", b"answer"))]:
            with self.assertRaises(Blocked):
                fn(self.path, b"seat", *args)
        reserve(self.path, b"other", b"one")

    def test_missing(self):
        absent = self.path.with_name("absent.sqlite")
        with self.assertRaises(sqlite3.OperationalError):
            reserve(absent, b"seat", b"one")
        self.assertFalse(absent.exists())
