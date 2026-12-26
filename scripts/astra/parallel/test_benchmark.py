"""CPU checks for bounded admission, accounting, failure and schema handling."""

import json
import sys
import time
from threading import Barrier, Lock

import pytest

from . import benchmark as b


class Script:
    def __init__(self, load, problem=None):
        self.barrier = Barrier(load)
        self.lock = Lock()
        self.calls = []
        self.problem = problem

    def query(self, data):
        with self.lock:
            self.calls.append(data)
            index = len(self.calls)
        if self.problem == "timeout" and index >= 9:
            raise TimeoutError
        if self.problem is None and 9 <= index <= 8 + self.barrier.parties:
            self.barrier.wait(timeout=5)
        budget = data.get("thinking_token_budget", 0)
        if self.problem == "ignored":
            budget = 0
        if self.problem == "over":
            budget += 1
        raw = json.dumps({"actions": [{"op": "idle"}], "memo": ""})
        if self.problem == "invalid":
            raw = '{"actions":[{"op":"invent"}],"memo":""}'
        usage = {"prompt_tokens": 880, "completion_tokens": budget + 19}
        if self.problem != "missing":
            usage["completion_tokens_details"] = {"reasoning_tokens": budget}
        time.sleep(0.003)
        return {"choices": [{"finish_reason": "stop", "message": {"content": raw}}], "usage": usage}


@pytest.fixture(scope="module")
def bank():
    return b.prompts()


@pytest.mark.parametrize("load", b.LOADS)
def test_pair(tmp_path, bank, load):
    runs = []
    for on in (False, True):
        stub = Script(load)
        root = tmp_path / str(on)
        result = b.cell(stub, *bank, root, 0, load, on, 0.20, 1, time.monotonic() + 15)
        assert not result["reason"]
        assert result["attempts"] >= load and result["valid_fraction"] == 1
        assert result["cap_fraction"] == (1 if on else None)
        assert result["mean_tokens"]["output"] == (2019 if on else 19)
        assert len((root / "calls.jsonl").read_text().splitlines()) == result["attempts"] + 8
        assert "messages" not in (root / "calls.jsonl").read_text()
        assert len({d["seed"] for d in stub.calls}) == len(stub.calls)
        assert all(d["chat_template_kwargs"]["enable_thinking"] == on for d in stub.calls)
        runs.append(sorted(stub.calls, key=lambda d: d["seed"]))
    for a, c in zip(*runs, strict=False):
        assert a["seed"] == c["seed"] and a["messages"] == c["messages"]
        assert "thinking_token_budget" not in a and a["max_tokens"] == 700
        assert c["max_tokens"] == 700 + c["thinking_token_budget"]


@pytest.mark.parametrize("problem", ["missing", "ignored", "over", "invalid", "timeout", "stop"])
def test_stop(bank, problem, tmp_path):
    stub = Script(8, problem)
    if problem == "stop":
        (tmp_path / "STOP").touch()
    r = b.cell(stub, *bank, tmp_path / "cell", 0, 8, True, 1, 1, time.monotonic() + 5)
    assert r["reason"] and r["valid"] == 0
    assert len(stub.calls) <= 16
    with pytest.raises(FileExistsError):
        b.cell(stub, *bank, tmp_path / "cell", 0, 8, True, 1, 1, time.monotonic() + 5)


def test_statistics():
    rows = [
        {"seconds": i, "valid": i != 20, "prompt": 882, "output": 40, "thinking": 0}
        for i in range(1, 21)
    ]
    result = b.summary(rows, 360, 2, False)
    assert result["median_s"] == 10.5 and result["p95_s"] == 19
    assert result["calls_h"] == 200 and result["valid_h"] == 190
    assert result["usd_408_calls"] == pytest.approx(4.08)
    assert result["usd_408_valid"] == pytest.approx(408 * 0.2 / 19)
    assert result["usd_1000_calls"] == 10


def test_default_offline(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "argv", ["benchmark", "--out", str(tmp_path / "unused")])
    monkeypatch.setattr(b, "check_server", lambda port: pytest.fail("network access"))
    b.main()
    assert not list(tmp_path.iterdir())


def test_partial_note(tmp_path, bank):
    from .note import note

    config = {
        "model": b.MODEL,
        "revision": b.REV,
        "vllm": b.VLLM,
        "configuration": "cpu",
        "usd_h": 1,
        "setup_s": 7,
    }
    (tmp_path / "plan.json").write_text(json.dumps(config))
    b.cell(
        Script(8, "invalid"), *bank, tmp_path / "8-off", 0, 8, False, 1, 1, time.monotonic() + 15
    )
    rendered = note(tmp_path)
    assert rendered.count("unavailable") == 7 and "preflight" in rendered
    assert "messages" not in rendered


@pytest.mark.parametrize("reason", ["TimeoutError", "RuntimeError", "budget"])
def test_mode_isolation(tmp_path, monkeypatch, reason):
    calls = []

    def fixture(server, bank, schema, root, slot, load, on, *args):
        assert server.timeout == 600
        calls.append((load, on))
        return {"reason": reason if load == 64 and not on else None}

    monkeypatch.setattr(b, "cell", fixture)
    monkeypatch.setattr(b, "prompts", lambda: ([], {}))
    monkeypatch.setattr(b, "check_server", lambda port: None)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "fixture",
            "--operator-approved",
            "--port",
            "18000",
            "--out",
            str(tmp_path / "out"),
            "--usd-hour",
            "1",
            "--setup-seconds",
            "1",
            "--configuration",
            "a" * 64,
        ],
    )
    with pytest.raises(SystemExit):
        b.main()
    assert calls[:5] == [(8, False), (8, True), (32, False), (32, True), (64, False)]
    assert calls[5:] == ([(64, True), (128, True)] if reason == "TimeoutError" else [])
