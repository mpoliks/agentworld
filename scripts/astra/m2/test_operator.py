from contextlib import contextmanager

import pytest

from scripts.astra.m1.cases import cases

from . import operator as op
from .power import sensitivity


def test_plans():
    used = {c["payload"]["seed"] for stage in op.STAGES for c in cases(stage)}
    for stage in op.STAGES:
        cells = op.plan(stage)
        seeds = {c["payload"]["seed"] for c in cells}
        assert not seeds & used
        used.update(seeds)
        if stage == "pilot":
            records = {
                c["id"]: {
                    "raw": '{"vote":"yes"}',
                    "latency_s": 1,
                    "prompt_tokens": 12,
                    "completion_tokens": 4,
                }
                for c in cells
            }
            r = op.report(stage, records)
            assert r["eligible"] and r["paired_disagreement"]["order"] == {
                "valid": 384,
                "different": 0,
            }
            for k in list(records)[:100]:
                records[k]["raw"] = None
            assert not op.report(stage, records)["eligible"]
    assert 0.88 < sensitivity(143, 0.3)["equivalence_at_zero"] < 0.89


def test_mock(tmp_path, monkeypatch):
    @contextmanager
    def stub(*args):
        yield None, {"chat_template": "test"}, 0

    monkeypatch.setattr(op, "BASE", tmp_path / "m2")
    monkeypatch.setattr(op.m1, "BASE", tmp_path / "lock")
    monkeypatch.setattr(op, "worker", stub)
    monkeypatch.setattr(op.m1, "review", lambda rev: None)
    monkeypatch.setattr(op.m1, "git", lambda *args: "")
    monkeypatch.setattr(
        op,
        "call",
        lambda *_: {
            "raw": '{"vote":"no"}',
            "latency_s": 1,
            "prompt_tokens": 10,
            "completion_tokens": 3,
        },
    )
    with pytest.raises(ValueError):
        op.launch("smoke", "fake", False)
    with pytest.raises(FileNotFoundError):
        op.launch("pilot", "fake", True)
    op.launch("smoke", "fake", True)
    assert op.verify("smoke", "fake")[0]["eligible"]
    with pytest.raises(RuntimeError):
        op.launch("smoke", "fake", True)
    with pytest.raises(ValueError):
        op.verify("smoke", "wrong")
    assert op.vote('{"vote":"yes","vote":"no"}') is None


def test_presentation():
    cells = {c["id"]: c["payload"] for c in op.plan("pilot")}
    for key, base in cells.items():
        if key.endswith("-base"):
            repeat, order, wording = (cells[key[:-4] + v] for v in ("repeat", "order", "wording"))
            assert dict(repeat, seed=base["seed"]) == base
            assert (
                order["json_schema"]["properties"]["vote"]["enum"]
                == base["json_schema"]["properties"]["vote"]["enum"][::-1]
            )
            assert (
                wording["messages"][1]["content"].replace("extra slot", "reserve")
                == base["messages"][1]["content"]
            )
