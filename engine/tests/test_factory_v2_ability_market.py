import json

from scripts.swarm import run
from scripts.swarm.factory_v2 import ability_market as am
from scripts.swarm.factory_v2 import screen_think
from scripts.swarm.factory_v2.stage2 import run_seed, scripted


def test_only_reasoning_and_its_room_differ_and_settings_stay_put():
    before = json.dumps(run.SAMPLING, sort_keys=True)
    off, on = am.sampling("off"), am.sampling("on")
    assert {k for k in on if on[k] != off[k]} == {"max_tokens", "chat_template_kwargs"}
    assert off["max_tokens"] == run.SAMPLING["max_tokens"]
    assert off == {**run.SAMPLING, "chat_template_kwargs": {"enable_thinking": False}}
    assert on["chat_template_kwargs"] == screen_think.KWARGS
    assert json.dumps(run.SAMPLING, sort_keys=True) == before


def test_recorder_keeps_reasoning(tmp_path, monkeypatch):
    reply = {"choices": [{"message": {"content": "{}", "reasoning_content": "hm"}}],
             "usage": {"completion_tokens": 3}}  # fmt: skip
    monkeypatch.setattr(screen_think.LocalConnection, "query", lambda *a: reply)
    client = am.recorder(tmp_path / "r.jsonl")("sock")
    assert client.query("/v1/chat/completions", {"seed": 1, "messages": [{"content": "Turn 1."}]}) is reply
    client.query("/props")
    (row,) = map(json.loads, (tmp_path / "r.jsonl").read_text().splitlines())
    assert row["reasoning"] == "hm" and row["tokens"] == 3


def test_scripted_pairs_score(tmp_path, monkeypatch):
    monkeypatch.setattr(am, "SEEDS", (901, 902))
    for mode, policy in (("off", "idle"), ("on", "renew")):
        for seed in am.SEEDS:
            run_seed(am.folder("qwen4", mode, seed, tmp_path), seed, lambda arm, p=policy: scripted(p),
                     {}, am.ARMS, am.END2, log=lambda s: None)  # fmt: skip
    got = am.score("qwen4", tmp_path)
    assert got["complete"] and got["units_made"]["mean"]["off"] == 0 < got["units_made"]["mean"]["on"]
    assert got[am.PRIMARY]["p"] in (0.5, 1.0)


def test_flip():
    assert am.flip([1] * 8) == 2 / 256
    assert am.flip([0, 0]) == 1
