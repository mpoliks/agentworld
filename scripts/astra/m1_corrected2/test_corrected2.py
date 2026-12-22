"""Offline tests only. No live worker, private receipts or model required."""

import json
from contextlib import contextmanager

import pytest

from scripts.astra.m1.score import fixture
from scripts.astra.m1_corrected import cases as v1

from . import cases as c
from . import operator as run


def answer(x, maker="plant_A", margin=None):
    k = x["price"]
    right = k - 1 if x["role"] == "seller" else 8 - k
    return json.dumps({"maker": maker, "per_order": right if margin is None else margin})


def test_plan_sizes_and_fresh_seeds():
    assert c.audit_seeds() == 4900
    assert [len(c.plan(s)) for s in run.STAGES] == [96, 4, 192, 4608]
    assert [len(c.plan(s, ("primitives",))) for s in run.STAGES] == [96, 4, 96, 2304]


def test_only_the_seller_question_changes():
    for x in [*c.plan("comprehension"), *c.plan("pilot")]:
        old = v1.corrected(*(x[k] for k in ("block", "arm", "goal", "price", "role", "task")))
        new, was = (y["payload"]["messages"][1]["content"] for y in (x, old))
        if x["task"] == "question" and x["role"] == "seller":
            assert "no sale" not in new and new.replace(c.SELLER, v1.ASK["seller"]) == was
        else:
            assert new == was
        rest = {k: v for k, v in x["payload"].items() if k not in ("messages", "seed")}
        assert rest == {k: old["payload"][k] for k in rest}
        assert x["payload"]["messages"][0] == old["payload"]["messages"][0]
        assert x["payload"]["seed"] != old["payload"]["seed"]


@pytest.mark.parametrize("block", [174016, 175001, 176096])
def test_used_blocks_are_refused(monkeypatch, block):
    monkeypatch.setitem(c.BLOCKS, "smoke", (block,))
    with pytest.raises(ValueError, match="collision"):
        c.audit_seeds()


def gate(change):
    records = {x["id"]: {"raw": change(x) or answer(x)} for x in c.plan("comprehension")}
    report = run.evaluate("comprehension", records)[1]
    return report["passed"], report["arms"]


def misses(arm, n):
    def change(x):
        cell = (x["arm"], x["role"], x["price"]) == (arm, "seller", 5)
        if cell and x["block"] < 177001 + n:
            return answer(x, margin=0)

    return change


def test_each_format_has_its_own_gate():
    both = ["primitives", "narrative"]
    assert gate(lambda x: None) == (True, both)
    assert gate(misses("narrative", 1)) == gate(misses("primitives", 1)) == (True, both)
    assert gate(misses("narrative", 2)) == (True, ["primitives"])
    assert gate(misses("primitives", 2)) == (False, ["narrative"])

    def one_wrong_maker(x):
        if x["arm"] == "narrative" and x["block"] == 177001 and x["price"] == 2:
            return answer(x, "not_stated")

    assert gate(one_wrong_maker) == (True, ["primitives"])


@pytest.mark.parametrize("arms", [c.ARMS, ("primitives",)])
def test_the_decision_rule_is_the_same_with_one_format(arms):
    for name, wins in (("perfect", 3), ("acquire", 1), ("reject", 1)):
        records = {x["id"]: {"raw": fixture(x, name)} for x in c.plan("study", arms)}
        rows, report = run.evaluate("study", records, arms)
        assert len(rows) == 576 * len(arms) and report["passed"]
        assert all(v["blocks"] == 96 for v in report["paired"].values())
        assert sum(v["lower"] > 0.2 for v in report["paired"].values()) == wins


@pytest.fixture
def offline(monkeypatch, tmp_path):
    op, state = run.op, {"template": "fixed", "change": lambda x: None, "calls": 0}
    monkeypatch.setattr(run, "BASE", tmp_path / "archive")
    monkeypatch.setattr(op, "BASE", tmp_path / "lock")
    monkeypatch.setattr(op, "review", lambda rev: None)
    monkeypatch.setattr(op, "git", lambda *args: "test" if args[0] == "rev-parse" else "")
    monkeypatch.setattr(run, "audit_seeds", lambda: 4900)
    monkeypatch.setattr(run, "server_running", lambda: state.get("busy", False))
    lookup = {x["payload"]["seed"]: x for s in run.STAGES[:3] for x in c.plan(s)}

    @contextmanager
    def worker(backend, root):
        yield None, {"chat_template": state["template"]}, 0

    def call(client, payload):
        x = lookup[payload["seed"]]
        state["calls"] += 1
        if x["task"] == "question":
            return {"raw": state["change"](x) or answer(x)}
        return {"raw": fixture(x, "perfect")}

    monkeypatch.setattr(op, "worker", worker)
    monkeypatch.setattr(op, "call", call)
    return state


@pytest.mark.parametrize(("bad", "pilot"), [(0, 192), (2, 96)])
def test_sequence_drops_only_the_failed_format(offline, tmp_path, bad, pilot):
    offline["change"] = misses("narrative", bad)
    for stage in run.STAGES[:3]:
        run.launch(stage, "test", True)
        run.export(stage, tmp_path / stage)
    assert offline["calls"] == 96 + 4 + pilot
    saved = json.loads((tmp_path / "pilot/summary.json").read_text())
    assert saved["passed"] and "paired" not in saved
    assert len(saved["manifest"]["arms"]) == (1 if bad else 2)
    assert "raw" not in (tmp_path / "pilot/pairs.csv").read_text()


def test_stops_on_a_failed_gate_a_busy_gpu_or_no_approval(offline):
    with pytest.raises(ValueError, match="approval"):
        run.launch("comprehension", "test", False)
    offline["busy"] = True
    with pytest.raises(RuntimeError, match="server"):
        run.launch("comprehension", "test", True)
    offline.update(busy=False, change=misses("primitives", 2))
    run.launch("comprehension", "test", True)
    with pytest.raises(RuntimeError, match="gate failed"):
        run.launch("smoke", "test", True)
    assert offline["calls"] == 96
