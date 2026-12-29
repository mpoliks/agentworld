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


class SyntheticCalls(unittest.TestCase):
    def setUp(self):
        from dispatch_guard import decision
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "decisions.sqlite"
        initialize(self.path)
        self.slot = decision(1201, "both", "A", 41, 1, "seat")
        self.sent = []

    def fake(self, key, request, timeout=False):
        reserve(self.path, key, request)
        self.sent.append(key)
        if timeout:
            raise TimeoutError
        receipt = self.path.with_name("answer")
        with receipt.open("xb") as f:
            f.write(b"synthetic response")
            f.flush()
            import os
            os.fsync(f.fileno())
        complete(self.path, key, request, receipt.read_bytes())

    def test_timeout(self):
        from dispatch_guard import decision
        with self.assertRaises(TimeoutError):
            self.fake(self.slot, b"example", True)
        for _ in range(33):
            with self.assertRaises(Blocked):
                self.fake(decision(1201, "both", "A", 41, 1, "seat"), b"example")
        self.assertEqual(self.sent, [self.slot])

    def test_completed(self):
        self.fake(self.slot, b"example")
        verify(self.path, self.slot, b"example", self.path.with_name("answer").read_bytes())
        for body in (b"example", b"altered"):
            with self.assertRaises(Blocked):
                self.fake(self.slot, body)
        self.assertEqual(self.sent, [self.slot])

    def test_coordinates(self):
        from dispatch_guard import decision
        ids = {decision(w,b,a,d,l,"seat") for w in (1201,1202) for b in ("both","no-notes")
               for a in ("a:b","a") for d in (41,42) for l in (1,2)}
        ids.update(decision(1201,"both","a",41,1,"judge",k) for k in (1,2))
        ids.add(decision(1201,"both","a",41,0,"machine"))
        ids.add(decision(1201,"both","a",41,0,"machine-judge",20))
        self.assertEqual(len(ids), 36)
        for args in [(1201,"grow","a",41,1,"seat"), (1201,"both","a",40,1,"seat"),
                     (1201,"both","a",41,True,"seat"), (1201,"both","a",41,1,"judge"),
                     (1201,"both","a",41,1,"machine")]:
            with self.assertRaises(Blocked):
                decision(*args)


class Aliases(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "aliases.sqlite"
        initialize(self.path)

    def entry(self, actor, kind="machine", day=41, world=1201, branch="both",
              model="fixture", body=b"question"):
        from dispatch_guard import bind, decision
        look = 0 if kind.startswith("machine") else 1
        slot = decision(world, branch, actor, day, look, kind, int(kind.endswith("judge")))
        return bind(self.path, slot, model, body)

    def test_unresolved_and_verified(self):
        first = self.entry("one")
        reserve(self.path, first, b"question")
        second = self.entry("two", day=42)
        self.assertEqual(first, second)
        with self.assertRaises(Blocked):
            reserve(self.path, second, b"question")
        with self.assertRaises(Blocked):
            verify(self.path, second, b"question", b"unconfirmed")
        complete(self.path, first, b"question", b"answer")
        verify(self.path, second, b"question", b"answer")
        with self.assertRaises(Blocked):
            reserve(self.path, second, b"question")

    def test_isolation(self):
        keys = [self.entry("a"), self.entry("b", branch="no-notes"),
                self.entry("b", world=1202), self.entry("b", model="other"),
                self.entry("c", body=b"other"), self.entry("a", "seat"),
                self.entry("b", "seat"), self.entry("a", "judge")]
        self.assertEqual(len(set(keys)), len(keys))
        self.assertEqual(keys[-1], self.entry("b", "machine-judge"))
        for change in (dict(model="other"), dict(body=b"other")):
            with self.assertRaises(Blocked):
                self.entry("a", **change)


class WireTests(unittest.TestCase):
    def setUp(self):
        from dispatch_guard import decision
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "wire.sqlite"
        initialize(self.path)
        self.first = decision(1201, "both", "machine A", 41, 0, "machine")
        self.second = decision(1201, "both", "machine B", 41, 0, "machine")
        self.wire = b'{"model":"fixture","args":{"x":1,"y":2}}'
        self.reordered = b'{"args":{"y":2,"x":1},"model":"fixture"}'
        self.calls = []

    def synthetic(self, slot, wire, lost=False):
        from dispatch_guard import reserve_json
        entry = reserve_json(self.path, slot, wire)
        self.calls.append(wire)
        if lost:
            raise TimeoutError
        complete(self.path, entry, wire, b"synthetic receipt")
        return entry

    def test_wire_alias(self):
        entry = self.synthetic(self.first, self.wire)
        for other in (self.first, self.second):
            with self.assertRaisesRegex(Blocked, "changed request"):
                self.synthetic(other, self.reordered)
        with self.assertRaisesRegex(Blocked, "completed slot"):
            self.synthetic(self.second, self.wire)
        verify(self.path, entry, self.wire, b"synthetic receipt")
        self.assertEqual(self.calls, [self.wire])

    def test_wire_timeout(self):
        with self.assertRaises(TimeoutError):
            self.synthetic(self.first, self.wire, True)
        for wire in (self.wire, self.reordered):
            with self.assertRaises(Blocked):
                self.synthetic(self.second, wire)
        self.assertEqual(self.calls, [self.wire])

    def test_invalid_wire(self):
        for wire in (b'{"model":"a","model":"b"}', b'{"model":"a","n":NaN}',
                     b'{"model":"a","n":1e999}', b'{}', b'[]', b'bad'):
            with self.assertRaises(Blocked):
                self.synthetic(self.first, wire)
        self.assertFalse(self.calls)
