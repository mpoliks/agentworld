"""Offline tests only. No live worker, private receipts or model required."""

import json
from contextlib import contextmanager

import pytest

from scripts.astra.m1.cases import case
from scripts.astra.m1.score import fixture

from . import cases as c
from . import operator as run


def answer(x, maker="plant_A", margin=None):
    k = x["price"]
    expected = k - 1 if x["role"] == "seller" else 8 - k
    return json.dumps({"maker": maker, "per_order": expected if margin is None else margin})


def test_plan():
    assert c.audit_seeds() == 4900
    assert [len(c.plan(s)) for s in run.STAGES] == [96, 4, 192, 4608]
    assert c.plan("pilot") == c.plan("pilot")
    for x in c.plan("pilot"):
        old = case(*(x[k] for k in ("block", "arm", "goal", "price", "role", "task")))
        assert old["labels"] == x["labels"]
        p = x["payload"]
        msg = p["messages"][1]["content"]
        assert "Plant A makes the kits for five of the firms." in msg
        assert msg.endswith(old["payload"]["messages"][1]["content"].rsplit("\n", 1)[1])
        assert p["messages"][0] == old["payload"]["messages"][0]
        assert {**old["payload"], "messages": p["messages"], "seed": p["seed"]} == p


def test_reject_consumed_block(monkeypatch):
    monkeypatch.setitem(c.BLOCKS, "smoke", (174016,))
    with pytest.raises(ValueError, match="collision"):
        c.audit_seeds()


@pytest.mark.parametrize("bad", [None, "{}", "true", "false", "NaN", "Infinity", '3,"per_order":3'])
def test_invalid(bad):
    raw = None if bad is None else '{"maker":"plant_A","per_order":' + bad + "}"
    assert not c.question_result(c.plan("comprehension")[0], raw)["valid"]


def test_gate():
    xs = c.plan("comprehension")
    records = {x["id"]: {"raw": answer(x)} for x in xs}

    def passed():
        return run.evaluate("comprehension", records)[1]["passed"]

    assert passed()
    a, b, *_ = [x for x in xs if (x["arm"], x["role"], x["price"]) == ("primitives", "seller", 3)]
    records[a["id"]]["raw"] = answer(a, "assembly_firms")
    assert not passed()
    records[a["id"]]["raw"] = answer(a, margin=5)
    assert passed()
    records[b["id"]]["raw"] = answer(b, margin=5)
    assert not passed()
    del records[b["id"]]
    with pytest.raises(ValueError):
        passed()


def test_controls():
    def records(stage, name):
        return {x["id"]: {"raw": fixture(x, name)} for x in c.plan(stage)}

    rows, report = run.evaluate("study", records("study", "perfect"))
    assert len(rows) == 1152 and report["passed"] and len(report["paired"]) == 3
    assert all(v["valid_difference"] == 1 and v["lower"] > 0.2 for v in report["paired"].values())
    _, blind = run.evaluate("study", records("study", "acquire"))
    assert any(v["valid_difference"] == 0 for v in blind["paired"].values())
    pilot = records("pilot", "perfect")
    for i, r in enumerate(pilot.values(), 1):
        r["raw"] = None
        if i >= 3:
            _, out = run.evaluate("pilot", pilot)
            assert out["passed"] == (i == 3) and "paired" not in out
        if i == 4:
            break


@pytest.fixture
def offline(monkeypatch, tmp_path):
    op = run.op
    monkeypatch.setattr(run, "BASE", tmp_path / "archive")
    monkeypatch.setattr(op, "BASE", tmp_path / "lock")
    monkeypatch.setattr(op, "review", lambda rev: None)
    monkeypatch.setattr(op, "git", lambda *args: "test" if args[0] == "rev-parse" else "")
    monkeypatch.setattr(run, "audit_seeds", lambda: 4900)
    state = {"template": "fixed", "maker": "plant_A", "calls": 0}
    lookup = {x["payload"]["seed"]: x for s in ("comprehension", "smoke") for x in c.plan(s)}

    @contextmanager
    def worker(backend, root):
        assert backend == "cuda"
        yield None, {"chat_template": state["template"]}, 0

    def call(client, payload):
        x = lookup[payload["seed"]]
        state["calls"] += 1
        if state.get("interrupt"):
            raise TimeoutError
        raw = answer(x, state["maker"]) if x["task"] == "question" else fixture(x, "perfect")
        return {"raw": raw}

    monkeypatch.setattr(op, "worker", worker)
    monkeypatch.setattr(op, "call", call)
    return state


def test_sequence(offline, tmp_path):
    with pytest.raises(ValueError):
        run.launch("comprehension", "test", False)
    with pytest.raises(FileNotFoundError):
        run.launch("smoke", "test", True)
    run.launch("comprehension", "test", True)
    with pytest.raises(RuntimeError):
        run.launch("comprehension", "test", True)
    offline["template"] = "changed"
    with pytest.raises(ValueError, match="Template"):
        run.launch("smoke", "test", True)
    offline["template"] = "fixed"
    run.launch("smoke", "test", True)
    assert offline["calls"] == 100
    dest = tmp_path / "public"
    run.export("smoke", dest)
    assert json.loads((dest / "summary.json").read_text())["passed"]
    assert "raw" not in (dest / "pairs.csv").read_text()
    (run.batch("smoke") / "complete.json").write_text('"bad"')
    with pytest.raises(ValueError, match="checksum"):
        run.prerequisites("pilot", "test")


def test_failed_gate(offline):
    offline["maker"] = "assembly_firms"
    run.launch("comprehension", "test", True)
    with pytest.raises(RuntimeError, match="gate failed"):
        run.launch("smoke", "test", True)
    assert offline["calls"] == 96


def test_no_repeat_on_timeout(offline):
    offline["interrupt"] = True
    with pytest.raises(TimeoutError):
        run.launch("comprehension", "test", True)
    with pytest.raises(RuntimeError, match="unresolved"):
        run.launch("comprehension", "test", True)
    assert offline["calls"] == 1
