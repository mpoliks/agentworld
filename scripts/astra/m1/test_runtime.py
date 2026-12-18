"""All local mocks. No sockets or subprocess GPU worker."""

import json
from contextlib import contextmanager

import pytest

from . import operator as op
from . import runtime
from .score import fixture

PROPS = {
    "build_info": runtime.BUILD,
    "chat_template": "fake-template",
    "total_slots": 1,
    "default_generation_settings": {"n_ctx": 4096},
}


class Stub:
    def __init__(self, cells):
        self.by_seed = {c["payload"]["seed"]: c for c in cells}
        self.calls = []

    def query(self, endpoint, p):
        assert endpoint == "/v1/chat/completions"
        self.calls.append(p["seed"])
        c = self.by_seed[p["seed"]]
        assert p == c["payload"] and len(p["messages"]) == 2
        return {
            "choices": [{"message": {"content": fixture(c, "perfect")}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 200, "completion_tokens": 11},
        }


def test_accounting_guard_and_slot():
    runtime.validate(PROPS)
    for k, v in [("build_info", "other"), ("total_slots", 2), ("chat_template", "")]:
        with pytest.raises(RuntimeError):
            runtime.validate({**PROPS, k: v})
    for pressure, swap, elapsed in [(2, 0, 1), (1, 257, 1), (1, 0, 301)]:
        with pytest.raises(RuntimeError):
            runtime.guard({"pressure": pressure, "swap_mib": swap}, 0, elapsed)
    for backend, name in runtime.DEVICES.items():
        f = runtime.flags(backend)
        assert f[f.index("--device") + 1] == name and f[f.index("--parallel") + 1] == "1"


def test_no_launch_without_review(monkeypatch):
    def forbidden(*args):
        pytest.fail("No GPU calls")

    monkeypatch.setattr(op, "worker", forbidden)
    with pytest.raises(ValueError):
        op.launch("smoke", "metal", None, False)
    with pytest.raises(ValueError):
        op.launch("smoke", "cuda", "unreviewed", True)


def test_mock_resume_seal_and_tamper(tmp_path, monkeypatch):
    cells = op.plan("smoke")
    transport = Stub(cells)

    @contextmanager
    def stub(*args):
        yield transport, PROPS, 0

    monkeypatch.setattr(op, "BASE", tmp_path)
    monkeypatch.setattr(op, "review", lambda rev: None)
    monkeypatch.setattr(op, "worker", stub)
    root = op.batch("smoke", "cuda")
    root.mkdir()
    r = runtime.call(transport, cells[0]["payload"])
    op.store(root, cells[0], r)
    with pytest.raises(FileExistsError):
        op.store(root, cells[0], r)
    with pytest.raises(ValueError):
        op.collect(root, cells)
    op.launch("smoke", "cuda", "fake", True)
    assert len(set(transport.calls)) == len(transport.calls) == 4
    meta, records = op.verify_batch(root, "smoke", "cuda")
    assert all(r["completion_tokens"] == 11 and r["latency_s"] >= 0 for r in records.values())
    with pytest.raises(RuntimeError):
        op.launch("smoke", "cuda", "fake", True)
    from .analysis import export

    meta["evidence"] = "SCRIPTED MOCK"
    export("smoke", records, tmp_path / "results", meta)
    assert json.loads((tmp_path / "results/summary.json").read_text())["overall"]["agreement"] == 1
    f = root / (cells[0]["id"] + ".json")
    f.write_text(f.read_text().replace('"completion_tokens": 11', '"completion_tokens": 999'))
    with pytest.raises(ValueError):
        op.verify_batch(root, "smoke", "cuda")


def test_public_reanalysis(tmp_path):
    from .analysis import export, reanalyse

    responses = {
        c["id"]: {
            "raw": fixture(c, "perfect"),
            "latency_s": 1,
            "prompt_tokens": 50,
            "completion_tokens": 12,
        }
        for c in op.plan("pilot")
    }
    out = tmp_path / "export"
    export("pilot", responses, out, {"stage": "pilot", "evidence": "SCRIPTED MOCK"})
    report = reanalyse(out)
    assert report["valid_fraction"] == 1
    assert all(x["positive"] == 4 for x in report["paired"].values())
    path = out / "pairs.csv"
    with path.open("a") as f:
        f.write(path.read_text().splitlines(keepends=True)[1])
    with pytest.raises(ValueError, match="duplicate"):
        reanalyse(out)
