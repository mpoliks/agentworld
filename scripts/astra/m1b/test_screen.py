"""Scripted checks for the worksheet-only check. No server or saved replies."""

import json
from contextlib import contextmanager

import pytest

from scripts.astra.m1b import operator as op
from scripts.astra.m1b import screen, study


class Stub:
    def __init__(self, wrong):
        self.wrong, self.calls, self.timeout = wrong, [], 0
        self.by_seed = {
            (c["payload"]["seed"], c["payload"]["max_tokens"]): c
            for stage in screen.BLOCKS
            for setup in screen.SETUPS
            for c in screen.plan(stage, setup)
        }

    def query(self, endpoint, payload=None):
        if endpoint == "/props":
            settings = {"n_ctx": screen.CONTEXT}
            return {"total_slots": screen.SLOTS, "default_generation_settings": settings}
        self.calls.append(payload["seed"])
        c = self.by_seed[payload["seed"], payload["max_tokens"]]
        _, k, role, fee, task = c["key"]
        sheet = {a: list(v) for a, v in study.truth(k, fee, role).items()}
        thinking = payload["chat_template_kwargs"]["enable_thinking"]
        if thinking in self.wrong:
            sheet[next(iter(sheet))][2] = 999
        body = {"work": "steps", **sheet} if task == "steps" else sheet
        message = {"content": json.dumps(body), "reasoning_content": "hm" if thinking else None}
        return {
            "choices": [{"message": message, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 400, "completion_tokens": 900},
        }


@pytest.fixture
def rig(tmp_path, monkeypatch):
    def use(wrong=()):
        stub = Stub(wrong)

        @contextmanager
        def fake(*args):
            yield stub, "template"

        monkeypatch.setattr(screen, "worker", fake)
        monkeypatch.setattr(op, "connect", lambda client: stub)
        return stub

    monkeypatch.setattr(op, "BASE", tmp_path)
    monkeypatch.setattr(screen, "EXPORT", tmp_path / "out")
    monkeypatch.setattr(screen, "git", lambda *a: "")
    monkeypatch.setattr(screen, "verify_weights", lambda *a: None)
    monkeypatch.setattr(op, "server_running", lambda: False)
    return use


def test_same_questions_fresh_blocks():
    plans = {s: screen.plan("check", s) for s in screen.SETUPS}
    assert all(len(p) == 96 for p in plans.values())
    gemma, qwen = plans["gemma4-reasoning"], plans["qwen4-reasoning"]
    assert [c["payload"] for c in gemma] == [c["payload"] for c in qwen]
    used = {b for r in (*study.BLOCKS.values(), study.blocks("study", 192)) for b in r}
    assert not used & {b for r in screen.BLOCKS.values() for b in r}
    c = plans["qwen4-steps"][0]
    original = study.request(tuple(c["key"]))["payload"]
    assert c["payload"]["messages"] == original["messages"]
    assert c["payload"]["json_schema"] == original["json_schema"]


def test_chooses_the_passing_setup_closest_to_m1(rig):
    with pytest.raises(ValueError):
        screen.launch("smoke", False)
    rig()
    screen.launch("smoke", True)
    stub = rig(wrong=(True,))
    screen.launch("check", True)
    assert len(stub.calls) == 3 * 96
    screen.export()
    result = screen.read(screen.EXPORT)
    assert result["passing"] == ["qwen4-steps"] == [result["chosen"]]
    assert result["setups"]["qwen4-steps"]["meets_exact_rule"]
    path = screen.EXPORT / "sheets.csv"
    lines = path.read_text().splitlines(keepends=True)
    path.write_text("".join(lines[:-1]))
    with pytest.raises(ValueError, match="Missing"):
        screen.read(screen.EXPORT)


def test_smoke_must_show_reasoning(rig, monkeypatch):
    stub = rig()
    real = stub.query

    def silent(endpoint, payload=None):
        reply = real(endpoint, payload)
        if payload:
            reply["choices"][0]["message"]["reasoning_content"] = None
        return reply

    monkeypatch.setattr(stub, "query", silent)
    screen.launch("smoke", True)
    with pytest.raises(RuntimeError, match="Smoke"):
        screen.launch("check", True)


def test_all_pass_prefers_gemma(rig):
    rig()
    screen.launch("smoke", True)
    screen.launch("check", True)
    data = [r for s in screen.SETUPS for r in screen.rows("check", s)]
    assert screen.report(data)["chosen"] == "gemma4-reasoning"
