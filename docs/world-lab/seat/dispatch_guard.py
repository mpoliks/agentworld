"""Offline serial dispatch interlock. No provider, network or credentials."""
from contextlib import closing, contextmanager
from hashlib import sha256
from pathlib import Path
import json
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
        db.execute("""CREATE TABLE bindings (
            decision TEXT PRIMARY KEY NOT NULL,
            entry TEXT NOT NULL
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


def decision(world, branch, actor, day, look, kind, ordinal=0):
    """Stable WHOLE1 identity, independent of body, worker, clock and retry."""
    if any(type(n) is not int for n in (world, day, look, ordinal)):
        raise Blocked("non-integer decision coordinate")
    if not 1201 <= world <= 1208 or type(actor) is not str or not actor.strip():
        raise Blocked("invalid world or actor")
    if branch == "grow":
        valid = 1 <= day <= 40
    else:
        valid = branch in ("as-it-was", "new-minds", "no-notes", "both") and 41 <= day <= 60
    if not valid:
        raise Blocked("branch and day disagree")
    if not ((kind == "seat" and 1 <= look <= 3 and ordinal == 0)
            or (kind == "judge" and 1 <= look <= 3 and 1 <= ordinal <= 10)
            or (kind == "machine-judge" and look == 0 and 1 <= ordinal <= 20)
            or (kind == "machine" and look == 0 and ordinal == 0)):
        raise Blocked("invalid call coordinates")
    return json.dumps(["WHOLE1", world, branch, actor, day, look, kind, ordinal],
                      separators=(",", ":")).encode()


def bind(path, slot, model, request):
    """Bind the logical decision before reserving. No authority to send."""
    fields = json.loads(slot)
    if decision(*fields[1:]) != slot or type(model) is not str or not model.strip():
        raise Blocked("invalid decision or model")
    _, world, branch, actor, day, look, kind, _ = fields
    if kind == "seat":
        label = f"{world}:{day}:{look}:{actor}"
    else:
        label = "mind" if kind == "machine" else "judge"
    entry = json.dumps([world, branch, model, label, digest(request)],
                       separators=(",", ":")).encode()
    key, target = digest(slot), digest(entry)
    with transaction(path) as db:
        db.execute("INSERT OR IGNORE INTO bindings VALUES(?,?)", (key, target))
        if db.execute("SELECT entry FROM bindings WHERE decision=?", (key,)).fetchone() != (target,):
            raise Blocked("changed binding")
    return entry


def reserve_json(path, slot, wire):
    """Offline JSON path. Reserve the canonical cache slot against exact bytes."""
    def unique(pairs):
        obj = dict(pairs)
        if len(pairs) != len(obj):
            raise Blocked("duplicate field")
        return obj

    digest(wire)
    try:
        body = json.loads(wire.decode("utf-8"), object_pairs_hook=unique)
        if not isinstance(body, dict) or not isinstance(body.get("model"), str):
            raise Blocked("missing model")
        canonical = json.dumps(body, sort_keys=True, allow_nan=False).encode()
    except (ValueError, RecursionError) as exc:
        raise Blocked("invalid request") from exc
    entry = bind(path, slot, body["model"], canonical)
    reserve(path, entry, wire)
    return entry
