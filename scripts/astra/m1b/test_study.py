"""Scripted checks only. No sockets, server or saved replies."""

import json
from contextlib import contextmanager

import numpy as np
import pytest

from scripts.astra.m1 import cases as m1
from scripts.astra.m1b import operator as op
from scripts.astra.m1b import study
from scripts.astra.m1b.controls import payoffs

PROPS = {"total_slots": op.SLOTS, "default_generation_settings": {"n_ctx": op.CONTEXT}}


def answer(c, policy):
    """A scripted respondent. `good` uses correct numbers when it can see them."""
    _, k, role, fee, task = c["key"]
    real = study.truth(k, fee, role)
    if task in study.SHEETS:
        wrong = policy == "blind" or (policy == "good" and task == "worksheet")
        sheet = {a: [0, 0, 100 if a == c["labels"][-1] else 1] if wrong else list(v) for a, v in real.items()}  # fmt: skip
        if policy == "broken" and task == "steps":
            return '{"work": "unfinished'
        return json.dumps({"work": "steps", **sheet} if task == "steps" else sheet)
    pick = "acquire" if role == "buyer" else "accept"
    lines = c["payload"]["messages"][1]["content"].splitlines()
    shown = {
        a: ln for a in c["labels"] for ln in lines if ln.startswith(a + " ") and ln.count(",") == 2
    }
    if shown and study.MASK not in "".join(shown.values()):
        values = {a: float(ln.rsplit(", ", 1)[1]) for a, ln in shown.items()}
        pick = max(values, key=values.get)
    if task == "table":
        pick = study.best({a: v[2] for a, v in real.items()})
    return json.dumps({"choice": pick})


class Stub:
    def __init__(self, policy, fail_after=None):
        self.policy, self.calls, self.fail_after = policy, [], fail_after

    def query(self, endpoint, payload=None):
        if endpoint == "/props":
            return PROPS
        if self.fail_after is not None and len(self.calls) >= self.fail_after:
            raise TimeoutError("scripted interruption")
        self.calls.append(payload["seed"])
        c = LOOKUP[payload["seed"]]
        labels = payload["json_schema"]["properties"]
        labels = (
            labels["choice"]["enum"] if "choice" in labels else [a for a in labels if a != "work"]
        )
        raw = answer({"key": c, "labels": labels, "payload": payload}, self.policy)
        return {
            "choices": [{"message": {"content": raw}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 300, "completion_tokens": 20},
        }


LOOKUP = {
    study.code("M1B-response", *key): key
    for stage, n in (("smoke", None), ("pilot", None), ("study", 96))
    for part in study.keys(stage, n)
    for key in part
}


@pytest.fixture
def rig(tmp_path, monkeypatch):
    def use(policy, fail_after=None):
        stub = Stub(policy, fail_after)

        @contextmanager
        def fake(*args):
            yield stub, "fake template"

        monkeypatch.setattr(op, "worker", fake)
        monkeypatch.setattr(op, "connect", lambda client: stub)
        return stub

    monkeypatch.setattr(op, "BASE", tmp_path)
    monkeypatch.setattr(op, "git", lambda *a: "")
    monkeypatch.setattr(op, "server_running", lambda: False)
    monkeypatch.setattr(op, "verify_weights", lambda *a: None)
    return use


def scored(policy, stage="pilot", n=None):
    records = {}
    for c in op.requests(stage, n, records):
        records[c["id"]] = {
            "raw": answer(c, policy),
            "prompt_tokens": 1,
            "completion_tokens": 1,
            "latency_s": 0.1,
        }
    return study.evaluate(stage, records, n)


def test_state_payoffs_match_the_ledger():
    for k in study.PRICES:
        for role, fees in (("buyer", (6, 4)), ("seller", (6,))):
            for fee in fees:
                for a, (normal, outage, expected) in study.truth(k, fee, role).items():
                    assert expected == payoffs(k, fee, role)[a]
                    assert abs(0.7 * normal + 0.3 * outage - expected) < 1e-9


def test_plan_size_and_seeds():
    sheets, decisions = study.keys("study", max(study.SIZES))
    assert len(sheets) + len(decisions) == study.PER_BLOCK * max(study.SIZES)
    every = [k for s, n in (("smoke", None), ("pilot", None), ("study", max(study.SIZES))) for part in study.keys(s, n) for k in part]  # fmt: skip
    seeds = [study.code("M1B-response", *k) for k in every]
    old = {c["payload"]["seed"] for s in ("smoke", "pilot", "study") for c in m1.cases(s)}
    assert len(set(seeds)) == len(seeds) and not old & set(seeds)


def test_routes_share_one_layout():
    sheet = {a: [111.0, 222, 333.5] for a in study.ACTIONS}
    key = (171001, 2, "buyer", 4)
    bodies = {
        t: study.request((*key, t), sheet if t in study.SOURCE else None)["payload"]
        for t in ("shown", "worked", "masked")
    }
    texts = {t: p["messages"][1]["content"] for t, p in bodies.items()}
    assert texts["shown"] == texts["worked"]
    assert texts["shown"].replace("111, 222, 333.5", "X.X, X.X, X.X") == texts["masked"]
    assert bodies["shown"]["messages"][0] == bodies["masked"]["messages"][0]
    blank = study.request((*key, "worked"), None)["payload"]["messages"]
    assert blank == bodies["masked"]["messages"]
    steps = study.request((*key, "steps"))["payload"]
    assert next(iter(steps["json_schema"]["properties"])) == "work"


def test_strict_parser():
    c = study.request((171001, 3, "seller", 6, "steps"))
    good = '"accept": [8, 8, 8], "reject": [10, 0, 7]}'
    assert study.parse(c, '{"work": "a", ' + good)[0] == "valid"
    for bad in (
        "{" + good,
        '{"work": " ", ' + good,
        '{"work": "a", "accept": [1, 1, 1], ' + good,
        '{"work": "a", "accept": [8, 8, 8]}',
        '{"work": "a", "accept": [8, 8, true], "reject": [10, 0, 7]}',
        '{"work": "a", "accept": [8, 8, NaN], "reject": [10, 0, 7]}',
        '{"work": "a", "accept": [8, 8, 1e9], "reject": [10, 0, 7]}',
        '{"work": "cut off',
    ):
        assert study.parse(c, bad) == ("invalid", None)
    assert study.parse(c, None) == ("missing", None)
    d = study.request((171001, 3, "seller", 6, "direct"))
    assert study.parse(d, '{"choice": "accept"}') == ("valid", "accept")
    assert study.parse(d, '{"choice": "acquire"}')[0] == "invalid"


def test_gate_reads_accuracy_not_choices():
    good, blind, broken = (study.gate(*scored(p)) for p in ("good", "blind", "broken"))
    assert good["go"] and not good["accuracy"]["worksheet"]["met"]
    assert not blind["go"] and blind["valid"]
    assert not broken["go"] and not broken["valid"]
    srows, crows = scored("good")
    for r in crows:
        r["pick"] = r["regret"] = r["choice"] = None
    assert study.gate(srows, crows) == good


def test_always_acquire_sheets_fail_the_minimum():
    srows, crows = scored("good")
    for r in srows:
        if r["role"] == "buyer":
            r["usable"] = r["price"] != 2
        else:
            r["usable"] = True
    result = study.gate(srows, crows)["accuracy"]["steps"]
    assert result["overall"] > study.MIN_USABLE and not result["met"]


def test_oracle_is_supported_and_reflex_is_not():
    good = study.summarise(*scored("good", "study", 96))
    assert good["claim"] and good["primary"]["joint"]["envelope"]
    assert not study.summarise(*scored("blind", "study", 96))["claim"]


def test_low_validity_blocks_the_claim():
    srows, crows = scored("good", "study", 96)
    worked = [r for r in crows if r["task"] == "table" and r["role"] == "seller"]
    for r in worked[:7]:
        r["status"] = "invalid"
    result = study.summarise(srows, crows)
    assert all(e["reading"] == "supported" for e in result["primary"].values())
    assert not result["feasible"] and not result["claim"]


def test_missing_answers_widen_the_bounds():
    _, crows = scored("good")
    for r in crows:
        if r["block"] == 171001 and r["task"] == "worked" and r["price"] == 3:
            r["pick"] = None
    first = study.series(crows)[0]
    assert tuple(first[4]) == (0, 1) and tuple(first[2]) == (0, 1)
    assert study.joint(False, None) == (0, 0) and study.joint(True, None) == (0, 1)


def test_sizing_is_cautious():
    _, crows = scored("good")
    result = study.size(crows, sims=300)
    assert result["blocks"] in study.SIZES
    assert min(result["sd"].values()) >= study.FLOORS.min()


def test_launch_resume_seal_export_and_tamper(rig, tmp_path):
    with pytest.raises(ValueError):
        op.launch("smoke", False)
    done = []
    for stop in (7, 25):  # once among the parallel sheets, once among the decisions
        stub = rig("good", fail_after=stop)
        with pytest.raises(TimeoutError):
            op.launch("smoke", True)
        done += stub.calls
    last = rig("good")
    op.launch("smoke", True)
    done += last.calls
    assert len(done) == len(set(done)) == study.PER_BLOCK and last.calls
    with pytest.raises(RuntimeError):
        op.launch("smoke", True)
    op.launch("pilot", True)
    assert op.decide()[1]["go"]
    out = tmp_path / "out"
    op.export("pilot", out)
    op.reanalyse(out)
    text = (out / "decisions.csv").read_text().splitlines(keepends=True)
    (out / "decisions.csv").write_text("".join([*text, text[1]]))
    with pytest.raises(ValueError, match="duplicate"):
        op.reanalyse(out)
    f = next(op.batch("pilot").glob("*-direct.json"))
    f.write_text(f.read_text().replace('"completion_tokens": 20', '"completion_tokens": 21'))
    with pytest.raises(ValueError):
        op.verify("pilot")


def test_failed_gate_blocks_the_study(rig):
    rig("blind")
    op.launch("smoke", True)
    op.launch("pilot", True)
    with pytest.raises(RuntimeError, match="gate"):
        op.launch("study", True)
    assert not op.batch("study").exists()


def test_interval_guards_against_constant_samples():
    lower, upper, envelope = study.interval(np.ones((96, 2)), 2)
    assert envelope and 0.6 < lower < 0.7 and upper == 1
