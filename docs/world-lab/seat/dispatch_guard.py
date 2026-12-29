"""Offline serial dispatch interlock. No provider, network or credentials."""
from contextlib import closing, contextmanager
from hashlib import sha256
from pathlib import Path
import sqlite3


class Blocked(RuntimeError):
    pass


def digest(data):
    if type(data) is not bytes or not data:
        raise Blocked("missing bytes")
    return sha256(data).hexdigest()


def initialize(path):
    """Explicit first creation only. Never call this as a recovery step."""
    path = Path(path)
    path.touch(mode=0o600, exist_ok=False)
    with transaction(path) as db:
        db.execute("""CREATE TABLE calls (
            slot TEXT PRIMARY KEY NOT NULL,
            request TEXT NOT NULL,
            receipt TEXT
        )""")


@contextmanager
def transaction(path):
    uri = Path(path).absolute().as_uri() + "?mode=rw"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.execute("PRAGMA synchronous=FULL")
        with db:
            db.execute("BEGIN IMMEDIATE")
            yield db


def reserve(path, slot, request):
    """Commit before dispatch. A previously seen slot never grants permission."""
    key, body = digest(slot), digest(request)
    with transaction(path) as db:
        prior = db.execute("SELECT request FROM calls WHERE slot=?", (key,)).fetchone()
        if prior and prior[0] != body:
            raise Blocked("changed request")
        if db.execute("SELECT 1 FROM calls WHERE receipt IS NULL LIMIT 1").fetchone():
            raise Blocked("unresolved dispatch")
        if prior:
            raise Blocked("completed slot")
        db.execute("INSERT INTO calls(slot,request) VALUES(?,?)", (key, body))


def complete(path, slot, request, receipt):
    """Only after separately validating and durably persisting a receipt."""
    with transaction(path) as db:
        updated = db.execute("""UPDATE calls SET receipt=?
            WHERE slot=? AND request=? AND receipt IS NULL""",
            (digest(receipt), digest(slot), digest(request)))
        if updated.rowcount != 1:
            raise Blocked("no matching pending dispatch")


def verify(path, slot, request, receipt):
    with transaction(path) as db:
        row = db.execute("SELECT request,receipt FROM calls WHERE slot=?", (digest(slot),)).fetchone()
        if row != (digest(request), digest(receipt)):
            raise Blocked("receipt mismatch")
